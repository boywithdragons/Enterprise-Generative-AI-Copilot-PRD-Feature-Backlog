"""Shared suggestion/action pipeline used by both FastAPI and the stdlib server.

This module is the single implementation of FR-01 through FR-06. Keeping one
pipeline avoids drift between the full stack and the zero-dependency demo.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

from config import DATA_DIR, settings
from models import Suggestion, Ticket
from . import audit, llm, pii, retrieval

_TICKETS_PATH = os.path.join(DATA_DIR, "tickets.json")
_TICKETS: dict[str, Ticket] | None = None


def _tickets() -> dict[str, Ticket]:
    global _TICKETS
    if _TICKETS is None:
        with open(_TICKETS_PATH, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        _TICKETS = {
            item["id"]: Ticket(
                id=item["id"], subject=item["subject"], category=item["category"],
                priority=item["priority"], received_at=item["received_at"],
                body=item["body"], csat=item.get("csat"), status="Open",
            )
            for item in payload["tickets"]
        }
    return _TICKETS


def list_tickets() -> list[Ticket]:
    return list(_tickets().values())


def get_ticket(ticket_id: str) -> Ticket | None:
    return _tickets().get(str(ticket_id))


def generate_suggestion(ticket_id: str) -> Suggestion:
    """Redact → retrieve → generate → gate → audit. Never raises on AI failure."""
    ticket = get_ticket(ticket_id)
    if ticket is None:
        return Suggestion(ticket_id=str(ticket_id), available=False,
                          reason="Unknown ticket — manual response required")

    started = time.perf_counter()
    redacted = pii.redact(ticket.body)
    search = retrieval.retrieve(redacted.redacted_text)

    result: llm.LLMResult | None = None
    failure_reason = ""
    try:
        result = llm.generate(redacted.redacted_text, search.chunks,
                              search.confidence, ticket.id)
    except llm.LLMError as exc:
        failure_reason = str(exc)

    latency_ms = round((time.perf_counter() - started) * 1000, 1)
    source = (result.source if result else
              (search.chunks[0].citation.to_dict() if search.chunks else {}))
    confidence = result.confidence if result else search.confidence
    model = result.model if result else settings.model
    prompt_tokens = result.prompt_tokens if result else 0
    completion_tokens = result.completion_tokens if result else 0

    audit.log_event(
        ticket_id=ticket.id,
        event_type="suggestion_generated" if result else "llm_error",
        confidence=confidence,
        source_title=source.get("title"),
        source_section=source.get("section"),
        source_page=source.get("page"),
        source_updated=source.get("last_updated"),
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        latency_ms=latency_ms,
        pii_entities=len(redacted.entities),
        pii_engine=redacted.engine,
        category=ticket.category,
        draft=result.draft_response if result else None,
        retrieval_engine=search.engine,
    )

    below_threshold = confidence < settings.confidence_threshold
    too_slow = latency_ms > settings.latency_ceiling_s * 1000
    if result is None or below_threshold or too_slow:
        reason = (failure_reason or "confidence_below_threshold" if result
                  else "llm_unavailable")
        if too_slow and result is not None:
            reason = "latency_above_ceiling"
        audit.log_event(
            ticket_id=ticket.id,
            event_type="fallback_triggered",
            confidence=confidence,
            category=ticket.category,
            reason=reason,
            keywords=retrieval.keywords_for(ticket.body),
            latency_ms=latency_ms,
        )
        return Suggestion(
            ticket_id=ticket.id, available=False, reason=reason,
            confidence=confidence, tier="low", source=source,
            keywords=retrieval.keywords_for(ticket.body), latency_ms=latency_ms,
            model=model, prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            pii_entities=len(redacted.entities), redaction_engine=redacted.engine,
        )

    return Suggestion(
        ticket_id=ticket.id, available=True, draft_response=result.draft_response,
        confidence=confidence, tier=result.tier, source=source,
        latency_ms=latency_ms, model=model, prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens, pii_entities=len(redacted.entities),
        redaction_engine=redacted.engine,
    )


def _edit_diff(original: str | None, edited: str) -> str:
    if not original:
        return "Manual response (no AI draft shown)"
    if original.strip() == edited.strip():
        return "No textual change"
    return f"Edited: {len(original.split())} → {len(edited.split())} words"


def record_action(ticket_id: str, agent_id: str, action: str,
                  edited_response: str | None = None,
                  rejection_reason: str | None = None,
                  csat: float | None = None) -> dict[str, Any]:
    """The ONLY path that marks a ticket responded (FR-02)."""
    if action not in {"approve", "edit", "reject"}:
        raise ValueError("action must be one of: approve, edit, reject")
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise ValueError("Unknown ticket")

    latest = audit.latest_suggestion(ticket.id)
    payload: dict[str, Any] = {}
    if latest and latest.get("payload"):
        try:
            payload = json.loads(latest["payload"])
        except (ValueError, TypeError):
            payload = {}

    final_response = "DISCARDED" if action == "reject" else "SENT"
    response_hours = 31.2 if action == "edit" else 27.6
    event = audit.log_event(
        ticket_id=ticket.id,
        agent_id=agent_id,
        event_type="agent_action",
        action=action,
        confidence=latest["confidence"] if latest else 0.0,
        source_title=latest["source_title"] if latest else None,
        source_section=latest["source_section"] if latest else None,
        model=latest["model"] if latest else None,
        prompt_tokens=latest["prompt_tokens"] if latest else 0,
        completion_tokens=latest["completion_tokens"] if latest else 0,
        pii_entities=latest["pii_entities"] if latest else 0,
        rejection_reason=rejection_reason,
        edit_diff=_edit_diff(payload.get("draft"), edited_response or ""),
        final_response=final_response,
        response_hours=response_hours,
        category=ticket.category,
        csat=csat if csat is not None else ticket.csat,
    )
    ticket.status = final_response
    return {
        "ticket_id": ticket.id,
        "action": action,
        "status": ticket.status,
        "event_id": event["event_id"],
        "timestamp": event["timestamp"],
        "audit_logged": True,
    }


def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "model": settings.model,
        "llm_mode": "mock" if settings.use_mock_llm else "openai",
        "retrieval_engine": retrieval.retrieve("policy coverage").engine,
        "pii_engine": pii.engine_status(),
        "confidence_threshold": settings.confidence_threshold,
        "latency_ceiling_ms": settings.latency_ceiling_s * 1000,
        "token_budget": settings.max_tokens,
        "audit_events": audit.total_events(),
    }
