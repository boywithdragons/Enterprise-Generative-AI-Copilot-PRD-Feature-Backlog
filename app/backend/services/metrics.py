"""Team Lead dashboard metrics (PRD FR-07, §15 KPIs and guardrails)."""
from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any

from config import settings
from . import audit

ASSUMED_CSAT_BASELINE = 4.2  # placeholder until the 30-day pre-launch baseline is measured


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((len(ordered) - 1) * pct)))
    return ordered[index]


def compute_dashboard() -> dict[str, Any]:
    events = audit.events(limit=5000)
    suggestions = [e for e in events if e["event_type"] == "suggestion_generated"]
    actions = [e for e in events if e["event_type"] == "agent_action"]
    fallbacks = [e for e in events if e["event_type"] == "fallback_triggered"]

    approved = sum(1 for e in actions if e["action"] == "approve")
    edited = sum(1 for e in actions if e["action"] == "edit")
    rejected = sum(1 for e in actions if e["action"] == "reject")
    shown = len(suggestions)
    requests = shown + len(fallbacks)

    csat_by_category: dict[str, list[float]] = defaultdict(list)
    override_by_category: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for event in actions:
        category = event["category"] or "Uncategorised"
        if event["csat"] is not None:
            csat_by_category[category].append(float(event["csat"]))
        bucket = override_by_category[category]
        bucket[1] += 1
        if event["action"] in {"edit", "reject"}:
            bucket[0] += 1

    all_csat = [float(e["csat"]) for e in actions if e["csat"] is not None]
    response_hours = [float(e["response_hours"]) for e in actions if e["response_hours"]]
    token_cost = sum(
        (float(e["prompt_tokens"] or 0) * settings.cost_per_1k_input +
         float(e["completion_tokens"] or 0) * settings.cost_per_1k_output) / 1000.0
        for e in events
    )
    resolved = sum(1 for e in actions if e["final_response"] == "SENT")

    hallucination_tags = sum(1 for e in actions if e["rejection_reason"] == "hallucination")
    pii_leaks = sum(1 for e in events if e["event_type"] == "pii_leak")
    avg_csat = mean(all_csat) if all_csat else 0.0
    fallback_rate = len(fallbacks) / requests if requests else 0.0
    hallucination_rate = hallucination_tags / shown if shown else 0.0

    guardrails = [
        {"name": "PII leakage incidents", "value": f"{pii_leaks}",
         "threshold": "0", "ok": pii_leaks == 0,
         "action_on_breach": "Immediate shutdown; root-cause analysis before restart"},
        {"name": "Hallucination-tagged rejections", "value": f"{hallucination_rate:.1%}",
         "threshold": "< 5 %", "ok": hallucination_rate < 0.05,
         "action_on_breach": "Pause suggestions; review prompt and retrieval"},
        {"name": "CSAT change vs baseline", "value": f"{avg_csat - ASSUMED_CSAT_BASELINE:+.2f}",
         "threshold": "> −0.3 pt", "ok": avg_csat - ASSUMED_CSAT_BASELINE > -0.3,
         "action_on_breach": "Activate human review for all suggestions"},
        {"name": "Fallback rate (7-day rolling)", "value": f"{fallback_rate:.1%}",
         "threshold": "≤ 25 %", "ok": fallback_rate <= 0.25,
         "action_on_breach": "Tune confidence threshold or expand policy corpus"},
    ]

    recent = [
        {
            "timestamp": e["timestamp"], "ticket_id": e["ticket_id"],
            "event_type": e["event_type"], "action": e["action"],
            "reason": e["rejection_reason"], "agent_id": e["agent_id"],
            "confidence": e["confidence"],
        }
        for e in reversed(events[-12:])
    ]

    mean_response = mean(response_hours) if response_hours else settings.baseline_response_hours
    return {
        "window": "All seeded demo events (no measured production baseline)",
        "suggestions_shown": shown,
        "actions_recorded": len(actions),
        "fallback_events": len(fallbacks),
        "ai_assist_rate": round((approved + edited) / shown, 4) if shown else 0.0,
        "override_rate": round((edited + rejected) / shown, 4) if shown else 0.0,
        "approve_rate": round(approved / shown, 4) if shown else 0.0,
        "avg_confidence": round(mean([float(e["confidence"]) for e in suggestions
                                      if e["confidence"] is not None]), 2) if shown else 0.0,
        "fallback_rate": round(fallback_rate, 4),
        "cost_per_resolution": round(token_cost / resolved, 5) if resolved else 0.0,
        "avg_csat": round(avg_csat, 2),
        "csat_by_category": {
            key: round(mean(values), 2) for key, values in sorted(csat_by_category.items())
        },
        "override_by_category": {
            key: round(overrides / total, 3) for key, (overrides, total)
            in sorted(override_by_category.items()) if total
        },
        "latency_p95_ms": round(_percentile(
            [float(e["latency_ms"]) for e in suggestions if e["latency_ms"]], 0.95), 1),
        "mean_first_response_hours": round(mean_response, 1),
        "response_time_reduction": round(
            (settings.baseline_response_hours - mean_response) / settings.baseline_response_hours, 4),
        "guardrails": guardrails,
        "recent_events": recent,
    }
