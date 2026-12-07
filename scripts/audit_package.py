#!/usr/bin/env python3
"""Re-audit the GitHub-ready package after every change.

Checks structure, syntax, JSON/XLSX/SVG validity, static demo correctness and
the live stdlib API on a free port. No third-party packages required.

    python scripts/audit_package.py
"""
from __future__ import annotations

import ast
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FAILURES: list[str] = []
PASSES = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASSES
    if condition:
        PASSES += 1
        print(f"  [PASS] {name}")
    else:
        FAILURES.append(name)
        print(f"  [FAIL] {name}" + (f" - {detail}" if detail else ""))


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def request(url: str, data: dict | None = None, method: str | None = None,
            as_json: bool = True):
    payload = json.dumps(data).encode() if data is not None else None
    req = Request(url, data=payload, method=method,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as response:
        text = response.read().decode("utf-8")
        return response.status, (json.loads(text) if as_json else text)


def audit_structure() -> None:
    print("-- structure --")
    required = [
        "README.md", "LICENSE", "CONTRIBUTING.md", "index.html",
        "Feature_Backlog_RICE.csv", "Feature_Backlog_RICE.xlsx",
        ".gitignore", ".github/workflows/validate.yml",
        "docs/PRD_Customer_Support_AI_Copilot.md", "docs/Architecture_Diagram.md",
        "docs/Architecture_Diagram.svg", "docs/Figma_Wireframes.md",
        "docs/Figma_Wireframes.svg", "docs/Dependency_Fix_Guide.md",
        "app/backend/config.py", "app/backend/main.py", "app/backend/models.py",
        "app/backend/requirements.txt", "app/backend/standalone_server.py",
        "app/backend/data/policies.json", "app/backend/data/tickets.json",
        "app/backend/services/audit.py", "app/backend/services/llm.py",
        "app/backend/services/metrics.py", "app/backend/services/pii.py",
        "app/backend/services/pipeline.py", "app/backend/services/retrieval.py",
        "app/backend/services/seed.py", "app/backend/tests/test_pipeline.py",
        "app/frontend/standalone.html", "app/frontend/react/package.json",
        "app/frontend/react/src/App.jsx", "scripts/run_demo.py",
        "scripts/diagnose.py", "scripts/build_static_demo.py",
        "scripts/audit_package.py", "scripts/seed_audit.py",
        "scripts/generate_rice_xlsx.py",
    ]
    missing = [path for path in required if not os.path.isfile(os.path.join(ROOT, path))]
    check("all required files present", not missing, ", ".join(missing))
    forbidden = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in {".git", "node_modules", "dist", "__pycache__", ".venv"}]
        for name in filenames:
            if name.endswith((".pyc", ".ps1")):
                forbidden.append(os.path.relpath(os.path.join(dirpath, name), ROOT))
    check("no compiled or shell-only artifacts", not forbidden, ", ".join(forbidden[:5]))
    with open(os.path.join(ROOT, ".gitignore"), "r", encoding="utf-8") as handle:
        ignored = handle.read()
    check(".gitignore excludes generated files",
          all(item in ignored for item in ("__pycache__", "*.py[cod]", "*.db",
                                           "node_modules", "dist", ".venv")))
    with open(os.path.join(ROOT, "README.md"), "r", encoding="utf-8") as handle:
        readme = handle.read()
    check("README documents Pages + Python launcher",
          "GitHub Pages" in readme and "python scripts/run_demo.py" in readme)


def audit_syntax_and_data() -> None:
    print("-- syntax and data --")
    py_files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in {".git", "node_modules", "dist", "__pycache__", ".venv"}]
        py_files.extend(os.path.join(dirpath, name) for name in filenames if name.endswith(".py"))
    invalid = []
    for path in py_files:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                ast.parse(handle.read(), filename=path)
        except (SyntaxError, UnicodeDecodeError) as exc:
            invalid.append(f"{os.path.relpath(path, ROOT)}: {exc}")
    check(f"Python syntax ({len(py_files)} files)", not invalid, "; ".join(invalid[:3]))

    for rel in ("app/backend/data/policies.json", "app/backend/data/tickets.json"):
        try:
            with open(os.path.join(ROOT, rel), "r", encoding="utf-8") as handle:
                json.load(handle)
            check(rel, True)
        except (ValueError, OSError) as exc:
            check(rel, False, str(exc))

    xlsx = os.path.join(ROOT, "Feature_Backlog_RICE.xlsx")
    try:
        with zipfile.ZipFile(xlsx) as bundle:
            ElementTree.fromstring(bundle.read("xl/worksheets/sheet1.xml"))
        check("XLSX workbook opens", True)
    except Exception as exc:
        check("XLSX workbook opens", False, str(exc))

    svg_root = os.path.join(ROOT, "docs")
    svgs = [name for name in os.listdir(svg_root) if name.endswith(".svg")]
    for name in svgs:
        try:
            ElementTree.parse(os.path.join(svg_root, name))
            check(f"SVG {name}", True)
        except Exception as exc:
            check(f"SVG {name}", False, str(exc))
    check("SVG diagrams found", len(svgs) >= 2)


def audit_static_demo() -> None:
    print("-- static GitHub Pages demo --")
    html_path = os.path.join(ROOT, "index.html")
    try:
        with open(html_path, "r", encoding="utf-8") as handle:
            html = handle.read()
        check("index.html generated", len(html) > 10000, f"{len(html)} bytes")
        check("no external runtime dependency",
              "<script src=" not in html and 'href="https:' not in html)
        check("static fallback present", "STATIC_MODE" in html and "mockApi" in html)
        check("demo data embedded", "DEMO_DATA =" in html and '"tickets"' in html)
        check("all API routes handled",
              all(route in html for route in
                  ["/api/health", "/api/tickets", "/api/suggestions",
                   "/api/actions", "/api/dashboard", "/api/audit",
                   "/api/demo/reset"]))
        check("no external runtime assets",
              'src="http' not in html and 'href="http' not in html)
    except OSError as exc:
        check("index.html generated", False, str(exc))


def audit_tests() -> None:
    print("-- unit tests --")
    backend = os.path.join(ROOT, "app", "backend")
    env = dict(os.environ, AUDIT_DB_PATH=os.path.join(tempfile.gettempdir(), "copilot_audit_pkg_test.db"))
    if os.path.exists(env["AUDIT_DB_PATH"]):
        os.remove(env["AUDIT_DB_PATH"])
    try:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
            cwd=backend, env=env, capture_output=True, text=True, timeout=120,
        )
        output = result.stdout + result.stderr
        match = re.search(r"Ran (\d+) tests", output)
        check("unittest suite passes",
              result.returncode == 0 and match is not None and "\nOK" in output,
              output.strip().splitlines()[-1] if output.strip() else "")
    except Exception as exc:
        check("unittest suite passes", False, str(exc))


def audit_live_api() -> None:
    print("-- live API --")
    port = free_port()
    server = os.path.join(ROOT, "app", "backend", "standalone_server.py")
    env = dict(os.environ, AUDIT_DB_PATH=os.path.join(tempfile.gettempdir(), "copilot_audit_pkg_api.db"))
    if os.path.exists(env["AUDIT_DB_PATH"]):
        os.remove(env["AUDIT_DB_PATH"])
    process = subprocess.Popen(
        [sys.executable, server, "--port", str(port)],
        cwd=os.path.join(ROOT, "app", "backend"), env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        ready = False
        for _ in range(60):
            time.sleep(0.2)
            try:
                status, _ = request(base + "/api/health")
                if status == 200:
                    ready = True
                    break
            except Exception:
                pass
        check("server starts", process.poll() is None and ready)
        if not ready:
            return
        status, health = request(base + "/api/health")
        check("health payload", health.get("status") == "ok")
        status, page = request(base + "/", as_json=False)
        check("UI served at /", status == 200 and "Agent Console" in page)
        status, tickets = request(base + "/api/tickets")
        check("tickets endpoint", status == 200 and len(tickets) >= 3)
        status, ticket = request(base + "/api/tickets/1042")
        check("ticket detail", status == 200 and ticket.get("id") == "1042")
        try:
            request(base + "/api/tickets/DOES-NOT-EXIST")
            check("unknown ticket returns 404", False)
        except HTTPError as exc:
            check("unknown ticket returns 404", exc.code == 404)
        status, suggestion = request(
            base + "/api/suggestions",
            {"ticket_id": "1042", "tier": "balanced", "temperature": 0},
        )
        check("suggestion generated", status == 200 and suggestion.get("available") is True)
        check("PII redacted in source",
              "john.smith@example.com" not in json.dumps(suggestion))
        check("citation present", bool(suggestion.get("source")))
        status, action = request(base + "/api/actions", {
            "ticket_id": "1042", "action": "approve", "agent_id": "A-17",
            "final_response": "Acknowledged.", "edited_text": "",
            "rejection_reason": "", "audit_extra": {},
        })
        check("action logged", status == 200 and action.get("audit_logged") is True)
        status, dashboard = request(base + "/api/dashboard")
        check("dashboard metrics", status == 200 and "guardrails" in dashboard)
        status, events = request(base + "/api/audit?ticket_id=1042")
        check("audit endpoint", status == 200 and len(events) >= 1)
        status, reset = request(base + "/api/demo/reset", {}, method="POST")
        check("demo reset", status == 200 and reset.get("reset") is True)
    except Exception as exc:
        check("live API checks", False, str(exc))
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def main() -> int:
    print(f"== GitHub package audit: {ROOT} ==")
    audit_structure()
    audit_syntax_and_data()
    audit_static_demo()
    audit_tests()
    audit_live_api()
    print(f"\n{PASSES} checks passed, {len(FAILURES)} failure(s).")
    if FAILURES:
        print("Failures: " + ", ".join(FAILURES))
        return 1
    print("PACKAGE READY: clone, run locally, or publish via GitHub Pages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
