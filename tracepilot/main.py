"""Record simulated investigations and their evidence."""
import os
from datetime import datetime, timezone
from uuid import uuid4
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from demoshop.main import app as demo_app, health, logs
from tracepilot.agent import MAX_MODEL_CALLS, MAX_TOOL_CALLS, PROMPT_VERSION, ProviderFailure, investigate
from tracepilot.gemini import make_provider
from tracepilot import slotsync, evaluation, connections
from tracepilot.improvement import Proposal, make_proposal_provider
from tracepilot.slotsync_report import PROMPT_VERSION as SLOTSYNC_PROMPT, generate, make_slotsync_provider

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./tracepilot.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
Session = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


class Investigation(Base):
    __tablename__ = "investigations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    service: Mapped[str] = mapped_column(String(40))
    problem: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="collected")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    agent_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    review: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    report: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    steps: Mapped[list["Step"]] = relationship(back_populates="investigation", cascade="all, delete-orphan", order_by="Step.id")


class Step(Base):
    __tablename__ = "investigation_steps"
    id: Mapped[int] = mapped_column(primary_key=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id", ondelete="CASCADE"))
    tool: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20))
    result: Mapped[dict] = mapped_column(JSON)
    arguments: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(nullable=True)
    investigation: Mapped[Investigation] = relationship(back_populates="steps")


class ImprovementProposal(Base):
    __tablename__ = "improvement_proposals"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    guidance: Mapped[str] = mapped_column(Text)
    feedback_ids: Mapped[list] = mapped_column(JSON)
    feedback_snapshot: Mapped[list] = mapped_column(JSON)
    provider: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), default="draft")


class EvaluationComparison(Base):
    __tablename__ = "evaluation_comparisons"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    proposal_id: Mapped[str] = mapped_column(ForeignKey("improvement_proposals.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    dataset: Mapped[str] = mapped_column(String(20))
    dataset_version: Mapped[str] = mapped_column(String(40))
    configuration: Mapped[dict] = mapped_column(JSON)
    model: Mapped[str] = mapped_column(String(120))
    results: Mapped[list] = mapped_column(JSON)


class LocalConnection(Base):
    __tablename__ = "local_connections"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(80))
    endpoint: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ConnectionInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    endpoint: str = Field(min_length=1, max_length=500)


def connection_json(item):
    return {"id": item.id, "name": item.name, "endpoint": item.endpoint, "created_at": item.created_at.isoformat()}




class CreateInvestigation(BaseModel):
    service: str = Field(pattern="^checkout$")
    problem: str = Field(min_length=1, max_length=2000)
    mode: Literal["collect", "agent"] = "collect"


app = FastAPI(title="TracePilot", description="Read-only simulated incident investigation")


@app.get("/connections")
def list_connections():
    with Session() as db:
        return [connection_json(item) for item in db.scalars(
            select(LocalConnection).order_by(LocalConnection.created_at.desc())).all()]


@app.post("/connections/test")
def test_connection(body: ConnectionInput):
    if not body.name.strip():
        raise HTTPException(422, "Name must not be blank")
    try:
        return connections.probe(body.endpoint)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@app.post("/connections", status_code=201)
def save_connection(body: ConnectionInput):
    if not body.name.strip():
        raise HTTPException(422, "Name must not be blank")
    try:
        endpoint = connections.local_endpoint(body.endpoint)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    with Session.begin() as db:
        item = LocalConnection(name=body.name.strip(), endpoint=endpoint)
        db.add(item)
        db.flush()
        return connection_json(item)


@app.delete("/connections/{connection_id}", status_code=204)
def delete_connection(connection_id: str):
    with Session.begin() as db:
        item = db.get(LocalConnection, connection_id)
        if not item:
            raise HTTPException(404, "Connection not found")
        db.delete(item)


class EndpointInvestigation(BaseModel):
    problem: str = Field(min_length=1, max_length=2000)


@app.post("/local-connections/{connection_id}/collect", status_code=201)
def collect_connection(connection_id: str, body: EndpointInvestigation):
    if not body.problem.strip():
        raise HTTPException(422, "Problem must not be blank")
    with Session() as db:
        connection = db.get(LocalConnection, connection_id)
        if not connection:
            raise HTTPException(404, "Connection not found")
        name, endpoint = connection.name, connection.endpoint
    observation = connections.probe(endpoint)
    observation["source"] = name
    with Session.begin() as db:
        item = Investigation(service="endpoint", problem=body.problem.strip(),
                             status="collected" if observation["status"] == "responding" else "partial")
        item.steps = [Step(tool="http_endpoint_probe", status="completed", result=observation)]
        db.add(item)
        db.flush()
        return serialize(item)


def serialize(item: Investigation):
    created_at = item.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return {"id": item.id, "service": item.service, "problem": item.problem, "status": item.status,
            "created_at": created_at.isoformat(),
            "review": item.review, "report": item.report, "agent_metadata": item.agent_metadata,
            "steps": [{"evidence_id": i, "tool": s.tool, "status": s.status, "result": s.result,
                       "arguments": s.arguments, "duration_ms": s.duration_ms} for i, s in enumerate(item.steps, 1)]}


@app.post("/investigations", status_code=201)
def create_investigation(body: CreateInvestigation):
    if not body.problem.strip():
        raise HTTPException(422, "Problem must not be blank")
    if body.mode == "agent":
        return create_agent_investigation(body)
    with Session.begin() as db:
        item = Investigation(service=body.service, problem=body.problem.strip())
        db.add(item)
        db.flush()
        for name, check in (("service_health", health), ("recent_logs", logs)):
            try:
                result = check() if name == "service_health" else check(20)
                item.steps.append(Step(tool=name, status="completed", result=result))
            except Exception:
                item.steps.append(Step(tool=name, status="failed", result={"error": "Evidence collection failed"}))
                item.status = "partial"
        db.flush()
        return serialize(item)


def create_agent_investigation(body: CreateInvestigation):
    try:
        provider = make_provider(body.service, body.problem.strip())
    except ProviderFailure as exc:
        raise HTTPException(503, str(exc)) from None
    try:
        run = investigate(provider)
    finally:
        provider.close()
    with Session.begin() as db:
        item = Investigation(
            service=body.service, problem=body.problem.strip(), status=run.status, report=run.report,
            agent_metadata={
                "provider": "gemini", "model": provider.model, "prompt_version": PROMPT_VERSION,
                "max_tool_calls": MAX_TOOL_CALLS, "max_model_calls": MAX_MODEL_CALLS,
                "timeout_ms": getattr(provider, "timeout_ms", None),
                "thinking_level": getattr(provider, "thinking_level", None),
                "model_calls": run.model_calls, "input_tokens": run.input_tokens,
                "output_tokens": run.output_tokens, "duration_ms": run.duration_ms, "error": run.error,
                "report_origin": run.report_origin,
                "validation_issue": run.validation_issue,
                "report_retries": run.report_retries,
            },
        )
        for step in run.steps:
            item.steps.append(Step(tool=step.tool, status=step.status, result=step.result,
                                   arguments=step.arguments, duration_ms=step.duration_ms))
        db.add(item)
        db.flush()
        return serialize(item)


class SlotSyncRequest(BaseModel):
    problem: str = Field(min_length=1, max_length=2000)
    mode: Literal["collect", "agent"] = "collect"


@app.post("/connections/slotsync/collect", status_code=201)
def collect_slotsync(body: SlotSyncRequest):
    """Collect and save local SlotSync observations without an agent request."""
    if not body.problem.strip():
        raise HTTPException(422, "Problem must not be blank")
    try:
        observation = slotsync.check()
    except ValueError:
        raise HTTPException(503, "Invalid SlotSync connection configuration") from None
    events = slotsync.recent_probe_events()
    app_events = slotsync.application_events()
    steps = [
        {"tool": "slotsync_workshop_probe", "status": "completed", "result": observation},
        {"tool": "slotsync_probe_events", "status": "completed", "result": events},
        {"tool": "slotsync_application_logs",
         "status": "completed" if app_events["status"] == "collected" else "failed",
         "result": app_events},
    ]
    status = "collected" if observation["status"] == "responding" and app_events["status"] == "collected" else "partial"
    report = metadata = None
    if body.mode == "agent":
        try:
            with Session() as session:
                active = session.scalars(select(ImprovementProposal).where(
                    ImprovementProposal.status == "active")).first()
                active_guidance = active.guidance if active else None
                active_id = active.id if active else None
            provider = (make_slotsync_provider(body.problem.strip(), steps, active_guidance)
                        if active_guidance else make_slotsync_provider(body.problem.strip(), steps))
        except ProviderFailure as exc:
            status = "failed"
            metadata = {"provider": "gemini", "model": os.environ.get("GEMINI_MODEL", ""),
                        "prompt_version": SLOTSYNC_PROMPT, "error": str(exc), "model_calls": 0,
                        "duration_ms": None, "input_tokens": None, "output_tokens": None,
                        "report_origin": None}
        else:
            try:
                result = generate(provider, steps)
            finally:
                provider.close()
            report = result.report
            status = "inconclusive" if report else "failed"
            metadata = {"provider": "gemini", "model": provider.model, "prompt_version": SLOTSYNC_PROMPT,
                        "guidance_id": active_id,
                        "model_calls": result.model_calls, "input_tokens": result.input_tokens,
                        "output_tokens": result.output_tokens, "duration_ms": result.duration_ms,
                        "error": result.error,
                        "report_origin": "backend_with_model_suggestions" if report else None}
    with Session.begin() as db:
        item = Investigation(service="slotsync", problem=body.problem.strip(), status=status,
                             report=report, agent_metadata=metadata)
        item.steps = [Step(tool=step["tool"], status=step["status"], result=step["result"]) for step in steps]
        db.add(item)
        db.flush()
        return serialize(item)


@app.get("/investigations")
def list_investigations():
    with Session() as db:
        return [serialize(item) for item in db.scalars(select(Investigation).order_by(Investigation.created_at.desc())).all()]


@app.get("/investigations/{investigation_id}")
def get_investigation(investigation_id: str):
    with Session() as db:
        item = db.get(Investigation, investigation_id)
        if item is None:
            raise HTTPException(404, "Investigation not found")
        return serialize(item)


class Review(BaseModel):
    verdict: Literal["supported", "needs_revision"]
    note: str = Field(default="", max_length=1000)


@app.put("/investigations/{investigation_id}/review")
def review_investigation(investigation_id: str, body: Review):
    """Replace the single local review without modifying the original evidence."""
    with Session.begin() as db:
        item = db.get(Investigation, investigation_id)
        if item is None:
            raise HTTPException(404, "Investigation not found")
        if not item.report:
            raise HTTPException(409, "A report is required for review")
        item.review = {
            "verdict": body.verdict,
            "note": body.note.strip(),
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }
        return serialize(item)


def proposal_json(item):
    return {"id": item.id, "created_at": item.created_at.isoformat(), "guidance": item.guidance,
            "feedback_ids": item.feedback_ids, "feedback_snapshot": item.feedback_snapshot, "provider": item.provider,
            "model": item.model, "status": item.status}


def comparison_json(item):
    return {"id": item.id, "proposal_id": item.proposal_id, "created_at": item.created_at.isoformat(),
            "dataset": item.dataset, "dataset_version": item.dataset_version,
            "configuration": item.configuration, "model": item.model, "results": item.results}


@app.get("/improvements")
def list_improvements():
    with Session() as db:
        proposals = db.scalars(select(ImprovementProposal).order_by(ImprovementProposal.created_at.desc())).all()
        comparisons = db.scalars(select(EvaluationComparison).order_by(EvaluationComparison.created_at.desc())).all()
        feedback = db.scalars(select(Investigation).where(Investigation.service == "slotsync")).all()
        eligible = [item for item in feedback if item.review and
                    item.review.get("verdict") == "needs_revision" and item.review.get("note")]
        comparison_feedback = []
        for comparison in comparisons:
            for row in comparison.results:
                for variant in ("baseline", "candidate"):
                    review = row[variant].get("review")
                    if review and review.get("verdict") == "needs_revision" and review.get("note"):
                        comparison_feedback.append({
                            "id": f"comparison:{comparison.id}:{row['case_id']}:{variant}",
                            "problem": f"Comparison {row['case_id']} ({variant})",
                            "note": review["note"],
                        })
        return {"proposals": [proposal_json(p) for p in proposals],
                "comparisons": [comparison_json(c) for c in comparisons],
                "feedback": [{"id": x.id, "problem": x.problem, "note": x.review["note"]} for x in eligible]
                            + comparison_feedback}


class ProposalRequest(BaseModel):
    feedback_ids: list[str] = Field(min_length=1, max_length=5)


@app.post("/improvements/proposals", status_code=201)
def create_proposal(body: ProposalRequest):
    if len(set(body.feedback_ids)) != len(body.feedback_ids):
        raise HTTPException(422, "Choose distinct reviews")
    with Session() as db:
        feedback = []
        for ident in body.feedback_ids:
            if ident.startswith("comparison:"):
                parts = ident.split(":")
                if len(parts) != 4 or parts[3] not in ("baseline", "candidate"):
                    raise HTTPException(422, "Invalid comparison review")
                comparison = db.get(EvaluationComparison, parts[1])
                row = next((r for r in comparison.results if r["case_id"] == parts[2]), None) if comparison else None
                review = row[parts[3]].get("review") if row else None
                if not review or review.get("verdict") != "needs_revision" or not review.get("note"):
                    raise HTTPException(422, "Choose reviews with revision notes")
                feedback.append({"problem": f"Comparison {parts[2]} ({parts[3]})", "note": review["note"]})
            else:
                item = db.get(Investigation, ident)
                if not item or item.service != "slotsync" or not item.review or (
                    item.review.get("verdict") != "needs_revision" or not item.review.get("note")
                ):
                    raise HTTPException(422, "Choose SlotSync reviews with revision notes")
                feedback.append({"problem": item.problem, "note": item.review["note"]})
    try:
        provider = make_proposal_provider(feedback)
        try:
            turn = provider.next_turn([])
        finally:
            provider.close()
        if len(turn.calls) != 1 or turn.calls[0].name != "submit_proposal":
            raise HTTPException(502, "Invalid proposal response")
        try:
            guidance = Proposal.model_validate(turn.calls[0].arguments).guidance
        except ValidationError:
            raise HTTPException(502, "Invalid proposal response") from None
    except ProviderFailure as exc:
        raise HTTPException(503, str(exc)) from None
    with Session.begin() as db:
        item = ImprovementProposal(guidance=guidance, feedback_ids=body.feedback_ids,
                                   feedback_snapshot=feedback, provider="gemini", model=provider.model, status="draft")
        db.add(item)
        db.flush()
        return proposal_json(item)


class CompareRequest(BaseModel):
    dataset: Literal["development", "heldout"] = "development"


@app.post("/improvements/proposals/{proposal_id}/compare", status_code=201)
def compare_proposal(proposal_id: str, body: CompareRequest):
    with Session() as db:
        item = db.get(ImprovementProposal, proposal_id)
        if not item:
            raise HTTPException(404, "Proposal not found")
        guidance = item.guidance
    # Capture model once so both sides use exactly the same configuration.
    from tracepilot.gemini import provider_settings
    try:
        _, model = provider_settings()
    except ProviderFailure as exc:
        raise HTTPException(503, str(exc)) from None
    results = evaluation.compare(body.dataset, guidance)
    with Session.begin() as db:
        from tracepilot.slotsync_report import INSTRUCTIONS
        item = EvaluationComparison(
            proposal_id=proposal_id, dataset=body.dataset, dataset_version=evaluation.DATASET_VERSION,
            configuration={"baseline_instructions": INSTRUCTIONS, "candidate_guidance": guidance,
                           "repetitions_per_case": 1, "order": "baseline_then_candidate"},
            model=model, results=results)
        db.add(item)
        db.flush()
        return comparison_json(item)


class ComparisonReview(BaseModel):
    case_id: str
    variant: Literal["baseline", "candidate"]
    verdict: Literal["supported", "needs_revision"]
    note: str = Field(default="", max_length=1000)


@app.put("/improvements/comparisons/{comparison_id}/review")
def review_comparison(comparison_id: str, body: ComparisonReview):
    with Session.begin() as db:
        comparison = db.get(EvaluationComparison, comparison_id)
        if not comparison:
            raise HTTPException(404, "Comparison not found")
        import copy
        results = copy.deepcopy(comparison.results)
        row = next((row for row in results if row["case_id"] == body.case_id), None)
        if not row or not row[body.variant]["report"]:
            raise HTTPException(409, "A report is required for review")
        row[body.variant]["review"] = {
            "verdict": body.verdict, "note": body.note.strip(),
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }
        comparison.results = results
        db.flush()
        return comparison_json(comparison)


@app.put("/improvements/proposals/{proposal_id}/adopt")
def adopt_proposal(proposal_id: str):
    with Session.begin() as db:
        proposal = db.get(ImprovementProposal, proposal_id)
        if not proposal:
            raise HTTPException(404, "Proposal not found")
        comparison = db.scalars(select(EvaluationComparison).where(
            EvaluationComparison.proposal_id == proposal_id,
            EvaluationComparison.dataset == "development").order_by(
                EvaluationComparison.created_at.desc())).first()
        if comparison is None:
            raise HTTPException(409, "Run a development comparison first")
        if not any(row["baseline"].get("report") and row["candidate"].get("report")
                   for row in comparison.results):
            raise HTTPException(409, "The comparison needs at least one completed pair")
        for other in db.scalars(select(ImprovementProposal).where(ImprovementProposal.status == "active")):
            other.status = "draft"
        proposal.status = "active"
        db.flush()
        return proposal_json(proposal)


@app.put("/improvements/baseline")
def reset_baseline():
    with Session.begin() as db:
        for proposal in db.scalars(select(ImprovementProposal).where(ImprovementProposal.status == "active")):
            proposal.status = "draft"
    return {"status": "baseline"}


app.mount("/demo", demo_app)
