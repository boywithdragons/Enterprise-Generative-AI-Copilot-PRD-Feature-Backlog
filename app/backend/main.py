"""FastAPI entry point for the Enterprise Customer Support AI Copilot.

Run: python -m uvicorn main:app --reload --port 8000
Docs: http://localhost:8000/docs

The zero-dependency equivalent is standalone_server.py; both call the same
services.pipeline implementation.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from services import audit, metrics, pipeline, seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed.seed_if_empty()
    yield


app = FastAPI(
    title="Customer Support AI Copilot — Prototype API",
    description="PRD-P01-v1.0 demo: grounded drafts, human approval gate, PII redaction, audit trail.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo only; restrict to console origin in production
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SuggestionRequest(BaseModel):
    ticket_id: str = Field(..., description="Ticket to generate a grounded draft for")


class ActionRequest(BaseModel):
    ticket_id: str
    agent_id: str = "A-17"
    action: str = Field(..., pattern="^(approve|edit|reject)$")
    edited_response: str | None = None
    rejection_reason: str | None = None
    csat: float | None = None


@app.get("/health")
@app.get("/api/health")  # alias used by the React console and standalone UI
def health() -> dict[str, Any]:
    return pipeline.health()


@app.get("/api/tickets")
def tickets() -> list[dict[str, Any]]:
    return [ticket.to_dict() for ticket in pipeline.list_tickets()]


@app.get("/api/tickets/{ticket_id}")
def ticket(ticket_id: str) -> dict[str, Any]:
    found = pipeline.get_ticket(ticket_id)
    if not found:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return found.to_dict()


@app.post("/api/suggestions")
def suggestions(request: SuggestionRequest) -> dict[str, Any]:
    return pipeline.generate_suggestion(request.ticket_id).to_dict()


@app.post("/api/actions")
def actions(request: ActionRequest) -> dict[str, Any]:
    try:
        return pipeline.record_action(
            request.ticket_id, request.agent_id, request.action,
            request.edited_response, request.rejection_reason, request.csat,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/dashboard")
def dashboard() -> dict[str, Any]:
    return metrics.compute_dashboard()


@app.get("/api/audit")
def audit_log(ticket_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
    return audit.events(limit=min(limit, 1000), ticket_id=ticket_id)


@app.post("/api/demo/reset")
def demo_reset() -> dict[str, Any]:
    """Demo-only: clear and reseed the local SQLite audit store."""
    audit.reset_demo_data()
    seed.seed_if_empty()
    return {"reset": True, "events": audit.total_events()}


# Serve the zero-build UI from the same origin when running only the backend.
_FRONTEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.isfile(os.path.join(_FRONTEND, "standalone.html")):
    from fastapi.responses import FileResponse

    @app.get("/", include_in_schema=False)
    def standalone_ui() -> FileResponse:
        return FileResponse(os.path.join(_FRONTEND, "standalone.html"))
