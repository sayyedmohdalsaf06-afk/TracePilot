"""Record simulated investigations and their evidence."""
import os
from datetime import datetime, timezone
from uuid import uuid4
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from demoshop.main import app as demo_app, health, logs
from tracepilot.agent import MAX_MODEL_CALLS, MAX_TOOL_CALLS, PROMPT_VERSION, ProviderFailure, investigate
from tracepilot.gemini import make_provider
from tracepilot import slotsync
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


class CreateInvestigation(BaseModel):
    service: str = Field(pattern="^checkout$")
    problem: str = Field(min_length=1, max_length=2000)
    mode: Literal["collect", "agent"] = "collect"


app = FastAPI(title="TracePilot", description="Read-only simulated incident investigation")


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
            provider = make_slotsync_provider(body.problem.strip(), steps)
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


app.mount("/demo", demo_app)
