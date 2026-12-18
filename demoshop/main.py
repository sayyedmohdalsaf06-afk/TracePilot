"""A small FastAPI service with a deliberately simulated checkout failure."""
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI(title="DemoShop", description="Fictional service with simulated data")
lock = Lock()
state = {"scenario": "healthy", "logs": []}


class Scenario(BaseModel):
    scenario: Literal["healthy", "database_failure", "checkout_unavailable", "insufficient_evidence", "slow_response"]


@app.post("/demo/scenario")
def set_scenario(body: Scenario):
    with lock:
        state["scenario"] = body.scenario
        state["logs"].clear()
    return {"scenario": body.scenario, "simulated": True}


@app.get("/health")
def health():
    with lock:
        failed = state["scenario"] == "database_failure"
        unavailable = state["scenario"] == "checkout_unavailable"
        unknown = state["scenario"] == "insufficient_evidence"
    return {"service": "checkout", "status": "unknown" if unknown else ("unavailable" if unavailable else "healthy"), "database": "unknown" if unknown else ("unreachable" if failed else "healthy"), "simulated": True}


@app.post("/checkout")
def checkout():
    with lock:
        if state["scenario"] == "checkout_unavailable":
            state["logs"].append({"service": "checkout", "level": "error", "message": "Checkout service unavailable"})
            return JSONResponse(status_code=503, content={"error": "checkout_unavailable", "simulated": True})
        if state["scenario"] == "insufficient_evidence":
            return JSONResponse(status_code=503, content={"error": "unknown", "simulated": True})
        if state["scenario"] == "slow_response":
            state["logs"].append({"service": "checkout", "level": "warning", "message": "Simulated checkout latency exceeded threshold"})
            return JSONResponse(status_code=200, content={"status": "completed", "simulated": True, "latency": "elevated"})
        if state["scenario"] == "database_failure":
            state["logs"].append({"service": "checkout", "level": "error", "message": "Database connection timed out"})
            state["logs"] = state["logs"][-100:]
            return JSONResponse(status_code=503, content={"error": "checkout_unavailable", "simulated": True})
        state["logs"].append({"service": "checkout", "level": "info", "message": "Demo checkout completed"})
        state["logs"] = state["logs"][-100:]
    return {"status": "completed", "simulated": True}


@app.get("/logs")
def logs(limit: int = 20):
    if not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 100")
    with lock:
        entries = list(state["logs"][-limit:])
    return {"entries": entries, "simulated": True}
