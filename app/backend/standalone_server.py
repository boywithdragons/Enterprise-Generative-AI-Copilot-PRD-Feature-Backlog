"""Zero-dependency demo server (Python standard library only).

    python app/backend/standalone_server.py [--port 8000]

Serves the interactive UI at http://localhost:PORT and exposes the same /api/*
contract as main.py by calling the shared services.pipeline. No pip, npm,
API key, or LLM network access is required.

The listener is dual-stack (IPv6 ::1 AND IPv4 127.0.0.1). Windows resolves
`localhost` to ::1 first; an IPv4-only bind made browsers report
ERR_CONNECTION_REFUSED (Error Code: -102).
"""
from __future__ import annotations

import argparse
import errno
import json
import os
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings  # noqa: E402
from services import audit, metrics, pii, pipeline, seed  # noqa: E402

FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
UI_PATH = os.path.join(FRONTEND_DIR, "standalone.html")


def _safe(text: object) -> str:
    """Make terminal output safe on cp1252 Windows consoles."""
    return str(text).encode("ascii", "replace").decode("ascii")


class PortUnavailable(Exception):
    def __init__(self, port: int, cause: OSError) -> None:
        super().__init__(f"port {port}")
        self.port = port
        self.cause = cause


def _port_in_use(exc: OSError) -> bool:
    return exc.errno == errno.EADDRINUSE or getattr(exc, "winerror", None) == 10048


class DualStackHTTPServer(ThreadingHTTPServer):
    """Threading HTTP server reachable on both ::1 and 127.0.0.1.

    Windows resolves `localhost` to IPv6 ::1 first. Binding only to 127.0.0.1
    makes browsers show ERR_CONNECTION_REFUSED (-102), so bind a dual-stack
    IPv6 socket when available and fall back to IPv4 if IPv6 is missing.
    """

    daemon_threads = True
    # Windows SO_REUSEADDR permits two processes to bind the same port, which
    # silently creates competing listeners. Keep it off so a second instance
    # fails fast with the friendly PortUnavailable message below.
    allow_reuse_address = False

    def __init__(self, port: int, handler: type[BaseHTTPRequestHandler]) -> None:
        self.port = port
        self.dual_stack = False
        self.bound_to = ""
        try:
            self.address_family = socket.AF_INET6
            super().__init__(("::", port), handler)
            # Confirm the kernel actually accepted V6ONLY=0.
            self.dual_stack = (self.socket.getsockopt(
                socket.IPPROTO_IPV6, socket.IPV6_V6ONLY) == 0)
            self.bound_to = ("[::] (dual-stack IPv6 + IPv4)" if self.dual_stack
                             else "[::] (IPv6 only)")
        except OSError as initial_error:
            sock = getattr(self, "socket", None)
            if sock is not None:
                sock.close()
            # A busy port is fatal. Falling back to IPv4 here would create a
            # second competing listener while another server already holds it.
            if _port_in_use(initial_error):
                raise PortUnavailable(port, initial_error) from initial_error
            try:
                self.address_family = socket.AF_INET
                super().__init__(("127.0.0.1", port), handler)
                self.bound_to = "127.0.0.1 (IPv4 only)"
            except OSError as exc:
                raise PortUnavailable(port, exc) from initial_error

    def server_bind(self) -> None:
        if self.address_family == socket.AF_INET6 and hasattr(socket, "IPV6_V6ONLY"):
            try:
                self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
            except OSError:
                pass
        super().server_bind()


class Handler(BaseHTTPRequestHandler):
    server_version = "CopilotDemo/1.0"

    def log_message(self, fmt: str, *args: object) -> None:
        sys.stderr.write("  %s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, status: int, payload: object, content_type: str = "application/json") -> None:
        if content_type == "application/json":
            body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        else:
            body = payload.encode("utf-8") if isinstance(payload, str) else payload  # type: ignore[assignment]
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send(200, {})

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path, query = parsed.path, parse_qs(parsed.query)
        try:
            if path == "/":
                if not os.path.isfile(UI_PATH):
                    self._send(404, {"error": "standalone.html not found"})
                    return
                with open(UI_PATH, "r", encoding="utf-8") as fh:
                    self._send(200, fh.read(), "text/html")
            elif path in ("/api/health", "/health"):
                self._send(200, pipeline.health())
            elif path == "/api/tickets":
                self._send(200, [t.to_dict() for t in pipeline.list_tickets()])
            elif path.startswith("/api/tickets/"):
                found = pipeline.get_ticket(path.rsplit("/", 1)[-1])
                self._send(200 if found else 404,
                           found.to_dict() if found else {"error": "Ticket not found"})
            elif path == "/api/dashboard":
                self._send(200, metrics.compute_dashboard())
            elif path == "/api/audit":
                ticket_id = query.get("ticket_id", [None])[0]
                limit = int(query.get("limit", ["200"])[0])
                self._send(200, audit.events(limit=min(limit, 1000), ticket_id=ticket_id))
            else:
                self._send(404, {"error": "Not found"})
        except Exception as exc:
            self._send(500, {"error": f"{type(exc).__name__}: {exc}"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            body = self._json_body()
        except (ValueError, UnicodeDecodeError) as exc:
            self._send(400, {"error": f"Invalid JSON: {exc}"})
            return

        try:
            if parsed.path == "/api/suggestions":
                self._send(200, pipeline.generate_suggestion(str(body.get("ticket_id", ""))).to_dict())
            elif parsed.path == "/api/actions":
                result = pipeline.record_action(
                    str(body.get("ticket_id", "")),
                    str(body.get("agent_id", "A-17")),
                    str(body.get("action", "")),
                    body.get("edited_response"),
                    body.get("rejection_reason"),
                    body.get("csat"),
                )
                self._send(200, result)
            elif parsed.path == "/api/demo/reset":
                audit.reset_demo_data()
                seed.seed_if_empty()
                self._send(200, {"reset": True, "events": audit.total_events()})
            else:
                self._send(404, {"error": "Not found"})
        except ValueError as exc:
            self._send(400, {"error": str(exc)})
        except Exception as exc:
            self._send(500, {"error": f"{type(exc).__name__}: {exc}"})


def _local_ipv4s() -> list[str]:
    """Non-loopback IPv4 addresses, useful if the browser is not on this PC."""
    found: list[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            address = info[4][0]
            if address != "127.0.0.1" and address not in found:
                found.append(address)
    except OSError:
        pass
    return found


def _print_redaction_demo() -> None:
    ticket = pipeline.list_tickets()[0]
    result = pii.redact(ticket.body)
    print("\n  PII gate : " + _safe(pii.engine_status()))
    print(f"  Ticket   : #{ticket.id} -> {_safe(result.redacted_text[:150])}...")
    masked = ", ".join(f"{e['type']}={e['masked']}" for e in result.entities)
    print(f"  Detected : {_safe(masked)}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-dependency AI Copilot demo server")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")))
    args = parser.parse_args()

    seeded = seed.seed_if_empty()
    print("=" * 74)
    print("  Enterprise Customer Support AI Copilot - zero-dependency demo")
    print("=" * 74)
    mode = ("mock LLM (no API key, no external calls)" if settings.use_mock_llm
            else "live LLM (uses OPENAI_API_KEY and outbound network)")
    print(f"  Mode     : {_safe(mode)}")
    print(f"  Audit DB : {_safe(pipeline.audit.settings.db_path)}")
    print(f"  Seeded   : {'yes (demo events)' if seeded else 'existing events kept'}")
    _print_redaction_demo()

    try:
        server = DualStackHTTPServer(args.port, Handler)
    except PortUnavailable as exc:
        print(f"\n  ERROR: port {exc.port} is already in use ({_safe(exc.cause)}).")
        print("  Fix: close the other app, or use a different port:")
        print(f"       python app/backend/standalone_server.py --port {args.port + 1}")
        print(f"       Windows: netstat -ano | findstr :{exc.port}\n")
        raise SystemExit(2) from None

    print(f"  Listening: {_safe(server.bound_to)}")
    print(f"  Open     : http://localhost:{args.port}")
    print(f"  Alt      : http://127.0.0.1:{args.port}")
    if server.dual_stack:
        print(f"  Alt      : http://[::1]:{args.port}")
    for address in _local_ipv4s():
        print(f"  LAN      : http://{address}:{args.port}")
    if not server.dual_stack:
        print("  NOTE     : IPv6 unavailable; use the 127.0.0.1 URL if localhost fails.")
    print("  Stop     : Ctrl+C\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Demo server stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
