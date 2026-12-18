"""Record simulated investigations and their evidence."""
import os
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from demoshop.main import health, logs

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
    steps: Mapped[list["Step"]] = relationship(back_populates="investigation", cascade="all, delete-orphan", order_by="Step.id")


class Step(Base):
    __tablename__ = "investigation_steps"
    id: Mapped[int] = mapped_column(primary_key=True)
    investigation_id: Mapped[str] = mapped_column(ForeignKey("investigations.id", ondelete="CASCADE"))
    tool: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20))
    result: Mapped[dict] = mapped_column(JSON)
    investigation: Mapped[Investigation] = relationship(back_populates="steps")


class CreateInvestigation(BaseModel):
    service: str = Field(pattern="^checkout$")
    problem: str = Field(min_length=1, max_length=2000)


app = FastAPI(title="TracePilot", description="Phase 1 evidence collection")


def serialize(item: Investigation):
    created_at = item.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return {"id": item.id, "service": item.service, "problem": item.problem, "status": item.status,
            "created_at": created_at.isoformat(),
            "steps": [{"tool": s.tool, "status": s.status, "result": s.result} for s in item.steps]}


@app.post("/investigations", status_code=201)
def create_investigation(body: CreateInvestigation):
    if not body.problem.strip():
        raise HTTPException(422, "Problem must not be blank")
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


app.mount("/demo", __import__("demoshop.main", fromlist=["app"]).app)
