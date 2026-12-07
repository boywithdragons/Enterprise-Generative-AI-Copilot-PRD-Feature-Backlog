"""Deterministic demo audit events so the dashboard has data on first run.

All events are synthetic. The seed never claims measured operational results.
"""
from __future__ import annotations

import json
import os
from typing import Any

from config import DATA_DIR
from . import audit, pii, retrieval

_TICKETS_PATH = os.path.join(DATA_DIR, "tickets.json")

# ticket id -> (action, rejection reason, edited)
_PLAN: dict[str, tuple[str, str | None, bool]] = {
    "1042": ("approve", None, False),
    "1043": ("edit", None, True),
    "1044": ("approve", None, False),
    "1045": ("reject", "wrong_clause", False),
    "1046": ("approve", None, False),
    "1048": ("approve", None, False),
    "1049": ("edit", None, True),
}

_HISTORICAL: list[tuple[str, str, str | None, bool]] = [
    ("Claim / Exclusion", "approve", None, False),
    ("Claim / Exclusion", "approve", None, False),
    ("Billing", "approve", None, False),
    ("Billing", "approve", None, False),
    ("Renewal", "approve", None, False),
    ("Motor Claim", "approve", None, False),
    ("Motor Claim", "approve", None, False),
    ("Claim / Cashless", "approve", None, False),
    ("Claim / Exclusion", "edit", None, True),
    ("Renewal", "approve", None, False),
    ("Billing", "approve", None, False),
    ("Motor Claim", "approve", None, False),
]


def _tickets() -> list[dict[str, Any]]:
    with open(_TICKETS_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)["tickets"]


def _seed_one(ticket_id: str, category: str, csat: float | None, body: str,
              action: str, reason: str | None, edited: bool, seq: int,
              force_fallback: bool = False) -> None:
    redacted = pii.redact(body)
    search = retrieval.retrieve(redacted.redacted_text)
    confidence = 0.62 if force_fallback else search.confidence
    source = search.chunks[0].citation.to_dict() if search.chunks else {}
    latency = round(980 + (seq * 37) % 620, 1)

    suggestion = audit.log_event(
        ticket_id=ticket_id,
        event_type="fallback_triggered" if force_fallback else "suggestion_generated",
        confidence=confidence,
        source_title=source.get("title"),
        source_section=source.get("section"),
        source_page=source.get("page"),
        source_updated=source.get("last_updated"),
        model="gpt-4o-mini (mock)",
        prompt_tokens=620 + (seq * 53) % 260,
        completion_tokens=130 + (seq * 17) % 70,
        latency_ms=latency,
        pii_entities=len(redacted.entities),
        pii_engine=redacted.engine,
        category=category,
        reason="confidence_below_threshold" if force_fallback else None,
        keywords=retrieval.keywords_for(body) if force_fallback else None,
    )

    if force_fallback:
        return

    response_hours = 27.6 if not edited else 31.2
    audit.log_event(
        ticket_id=ticket_id,
        agent_id=f"A-{10 + seq % 12}",
        event_type="agent_action",
        action=action,
        confidence=confidence,
        source_title=source.get("title"),
        source_section=source.get("section"),
        model="gpt-4o-mini (mock)",
        prompt_tokens=suggestion["prompt_tokens"],
        completion_tokens=suggestion["completion_tokens"],
        latency_ms=latency,
        pii_entities=len(redacted.entities),
        rejection_reason=reason,
        edit_diff="Drafted paragraph 2 reworded for tone" if edited else None,
        final_response="SENT" if action in {"approve", "edit"} else "DISCARDED",
        response_hours=response_hours,
        category=category,
        csat=csat,
    )


def seed_if_empty() -> bool:
    """Seed once. Returns True when data was inserted."""
    if audit.total_events() > 0:
        return False

    tickets = _tickets()
    by_id = {ticket["id"]: ticket for ticket in tickets}
    seq = 0
    for ticket_id, (action, reason, edited) in _PLAN.items():
        ticket = by_id[ticket_id]
        _seed_one(ticket_id, ticket["category"], ticket.get("csat"), ticket["body"],
                  action, reason, edited, seq)
        seq += 1

    # Low-confidence ticket -> fallback only.
    odd = by_id["1047"]
    _seed_one(odd["id"], odd["category"], odd.get("csat"), odd["body"],
              "none", None, False, seq, force_fallback=True)
    seq += 1

    for i, (category, action, reason, edited) in enumerate(_HISTORICAL):
        _seed_one(f"H-{i + 1:03d}", category, round(4.0 + (i % 7) * 0.1, 1),
                  "Historical claim query about policy coverage and waiting period",
                  action, reason, edited, seq)
        seq += 1

    return True
