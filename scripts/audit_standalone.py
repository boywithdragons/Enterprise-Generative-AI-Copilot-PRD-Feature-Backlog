#!/usr/bin/env python3
"""Error-path audit for the zero-dependency demo server.

Start the server first, then run:

    python scripts/audit_standalone.py http://127.0.0.1:8000
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

# Default to `localhost` on purpose: Windows resolves it to IPv6 ::1 first.
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
_failures: list[str] = []


def request(method: str, path: str, body: bytes | None = None,
            headers: dict[str, str] | None = None,
            base: str | None = None) -> tuple[int, str]:
    req = urllib.request.Request((base or BASE) + path, data=body, method=method,
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, f"{type(exc).__name__}: {exc}"


def check(name: str, condition: bool, detail: object = "") -> None:
    print(f"  [{'PASS' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not condition:
        _failures.append(name)


def main() -> int:
    print(f"Standalone-server audit — {BASE}")

    status, html = request("GET", "/")
    check("GET / serves UI", status == 200 and "Agent Console" in html)

    status, body = request("GET", "/api/health")
    check("GET /api/health", status == 200 and json.loads(body)["status"] == "ok")

    # Regression guard for Error Code -102: both loopback stacks must answer.
    port = urlparse(BASE).port or 80
    for label, host in (("IPv4 127.0.0.1", "http://127.0.0.1"),
                        ("IPv6 [::1]", "http://[::1]")):
        try:
            status, body = request("GET", "/api/health", base=f"{host}:{port}")
            check(f"{label} reachable", status == 200)
        except Exception as exc:
            check(f"{label} reachable", False, str(exc))

    status, body = request("GET", "/api/tickets")
    check("GET /api/tickets", status == 200 and len(json.loads(body)) >= 8)

    status, body = request("POST", "/api/suggestions",
                           json.dumps({"ticket_id": "1042"}).encode(),
                           {"Content-Type": "application/json"})
    data = json.loads(body)
    check("suggestion path", status == 200 and data["available"] is True)

    status, body = request("POST", "/api/suggestions",
                           json.dumps({"ticket_id": "1047"}).encode(),
                           {"Content-Type": "application/json"})
    check("fallback path", status == 200 and json.loads(body)["available"] is False)

    status, body = request("POST", "/api/actions",
                           json.dumps({"ticket_id": "1042", "action": "auto-send"}).encode(),
                           {"Content-Type": "application/json"})
    check("invalid action -> 400", status == 400, f"HTTP {status}")

    status, body = request("POST", "/api/suggestions", b"{not json",
                           {"Content-Type": "application/json"})
    check("malformed JSON -> 400", status == 400, f"HTTP {status}")

    status, body = request("GET", "/api/tickets/9999")
    check("unknown ticket -> 404", status == 404, f"HTTP {status}")

    status, body = request("GET", "/does-not-exist")
    check("unknown route -> 404", status == 404, f"HTTP {status}")

    status, body = request("OPTIONS", "/api/health")
    check("CORS preflight -> 200", status == 200, f"HTTP {status}")

    status, body = request("GET", "/api/audit?ticket_id=1042&limit=5")
    check("audit query", status == 200 and len(json.loads(body)) > 0)

    status, body = request("GET", "/api/dashboard")
    payload = json.loads(body)
    check("dashboard metrics", status == 200 and payload["suggestions_shown"] > 0)

    status, body = request("POST", "/api/demo/reset", b"{}", {"Content-Type": "application/json"})
    check("demo reset", status == 200 and json.loads(body)["reset"] is True)

    print(f"\n  {len(_failures)} failure(s).")
    return 1 if _failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
