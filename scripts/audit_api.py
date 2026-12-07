#!/usr/bin/env python3
"""FastAPI smoke audit for the prototype.

Requires fastapi + httpx (see app/backend/requirements.txt). Run from the
repository root with an environment that has those packages:

    python scripts/audit_api.py

Exits non-zero on the first failed check. All calls go through FastAPI's
TestClient, so no network port is needed.
"""
from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app", "backend"))
sys.path.insert(0, BACKEND)

# Keep the audit out of the repository DB and make it deterministic.
os.environ.setdefault("USE_MOCK_LLM", "true")
os.environ.setdefault(
    "AUDIT_DB_PATH", os.path.join(tempfile.gettempdir(), "copilot_audit_api_test.db")
)
if os.path.exists(os.environ["AUDIT_DB_PATH"]):
    os.remove(os.environ["AUDIT_DB_PATH"])

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

client = TestClient(app)
_failures: list[str] = []


def check(name: str, condition: bool, detail: object = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail else ""))
    if not condition:
        _failures.append(name)


def main() -> int:
    print("FastAPI audit — PRD-P01 prototype")
    health = client.get("/health")
    check("GET /health", health.status_code == 200 and health.json()["status"] == "ok")

    alias = client.get("/api/health")
    check("GET /api/health (React/UI alias)", alias.status_code == 200
          and alias.json()["status"] == "ok")

    tickets = client.get("/api/tickets")
    check("GET /api/tickets", tickets.status_code == 200 and len(tickets.json()) >= 8,
          f"{len(tickets.json())} tickets")

    good = client.post("/api/suggestions", json={"ticket_id": "1042"}).json()
    check("suggestion for grounded ticket", good.get("available") is True,
          f"tier={good.get('tier')} confidence={good.get('confidence')}")
    check("source citation present", bool(good.get("source", {}).get("title")))
    check("PII redaction reported", good.get("pii_entities", 0) >= 6,
          f"{good.get('pii_entities')} entities")

    draft = good.get("draft_response", "")
    check("no raw PII in draft", all(secret not in draft for secret in
          ["john.smith@example.com", "POL-2024-00123", "ACC-456789", "John Smith"]))

    fallback = client.post("/api/suggestions", json={"ticket_id": "1047"}).json()
    check("fallback for out-of-corpus ticket", fallback.get("available") is False,
          fallback.get("reason"))
    check("fallback keywords provided", len(fallback.get("keywords", [])) > 0)

    unknown = client.post("/api/suggestions", json={"ticket_id": "9999"}).json()
    check("unknown ticket is safe", unknown.get("available") is False)

    action = client.post("/api/actions", json={"ticket_id": "1042", "agent_id": "A-17",
                                               "action": "approve"})
    check("POST /api/actions approve", action.status_code == 200
          and action.json().get("status") == "SENT")

    invalid = client.post("/api/actions", json={"ticket_id": "1042", "action": "auto-send"})
    check("invalid action rejected by contract", invalid.status_code == 422,
          f"HTTP {invalid.status_code}")

    dashboard = client.get("/api/dashboard")
    payload = dashboard.json()
    check("GET /api/dashboard", dashboard.status_code == 200)
    check("guardrails present", len(payload.get("guardrails", [])) == 4)
    check("metrics computed", payload.get("suggestions_shown", 0) > 0
          and 0.0 <= payload.get("override_rate", -1) <= 1.0)

    audit_events = client.get("/api/audit", params={"ticket_id": "1042"})
    check("GET /api/audit", audit_events.status_code == 200 and len(audit_events.json()) > 0,
          f"{len(audit_events.json())} events")

    root = client.get("/")
    check("standalone UI served", root.status_code == 200 and "Agent Console" in root.text)

    reset = client.post("/api/demo/reset")
    check("demo reset", reset.status_code == 200 and reset.json().get("reset") is True)

    print(f"\n  {len(_failures)} failure(s).")
    return 1 if _failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
