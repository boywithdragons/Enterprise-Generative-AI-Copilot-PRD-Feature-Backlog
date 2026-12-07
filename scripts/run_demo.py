#!/usr/bin/env python3
"""One-command launcher for the zero-dependency demo (no PowerShell needed).

    python scripts/run_demo.py

Clears stale listeners on port 8000, starts the stdlib server in its own
process, waits until /api/health answers, then opens the console in your
default browser. Works on Windows, macOS and Linux.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import webbrowser
from urllib.request import urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SERVER = os.path.join(ROOT, "app", "backend", "standalone_server.py")
PORT = int(os.getenv("PORT", "8000"))
URL = f"http://127.0.0.1:{PORT}/"


def _listeners(port: int) -> set[str]:
    """PIDs currently listening on the port, without third-party packages."""
    if os.name == "nt":
        try:
            output = subprocess.run(
                ["netstat", "-ano", "-p", "TCP"],
                capture_output=True, text=True, timeout=15,
            ).stdout
        except Exception:
            return set()
        pids = set()
        for line in output.splitlines():
            parts = line.split()
            if len(parts) >= 5 and parts[1].endswith(f":{port}") \
                    and parts[3].upper() == "LISTENING":
                # Only kill Python processes; ignore unrelated port owners.
                try:
                    tasklist = subprocess.run(
                        ["tasklist", "/FI", f"PID eq {parts[4]}", "/FO", "CSV", "/NH"],
                        capture_output=True, text=True, timeout=10,
                    ).stdout.lower()
                except Exception:
                    continue
                if "python.exe" in tasklist:
                    pids.add(parts[4])
        return pids

    # POSIX fallback: lsof, then fuser.
    try:
        result = subprocess.run(
            ["lsof", "-nP", "-iTCP", f"-sTCP:LISTEN"],
            capture_output=True, text=True, timeout=10,
        )
        pids = {
            parts[1] for line in result.stdout.splitlines()
            for parts in [line.split()]
            if len(parts) > 1 and parts[1].isdigit()
            and parts[-1].endswith(f":{port}")
        }
        if pids:
            return pids
    except FileNotFoundError:
        pass
    try:
        result = subprocess.run(["fuser", "-n", "tcp", f"{port}"],
                                capture_output=True, text=True, timeout=10)
        return {pid for pid in result.stdout.split() if pid.isdigit()}
    except FileNotFoundError:
        return set()


def _stop_stale_servers(port: int) -> None:
    for pid in _listeners(port):
        print(f"  Stopping stale server PID {pid}")
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True)
            else:
                os.kill(int(pid), signal.SIGTERM)
        except Exception as exc:
            print(f"    Could not stop PID {pid}: {exc}")


def main() -> int:
    if not os.path.isfile(SERVER):
        print(f"Server not found: {SERVER}")
        return 1

    print("== Copilot demo launcher ==")
    _stop_stale_servers(PORT)

    options: dict = {}
    if os.name == "nt":
        options["creationflags"] = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    else:
        options["start_new_session"] = True
    process = subprocess.Popen(
        [sys.executable, SERVER, "--port", str(PORT)], cwd=ROOT, **options
    )

    ready = False
    for _ in range(60):
        time.sleep(0.25)
        try:
            with urlopen(f"http://127.0.0.1:{PORT}/api/health", timeout=2) as response:
                if response.status == 200:
                    ready = True
                    break
        except Exception:
            pass

    if not ready:
        print("  FAILED to reach the server.")
        print("  Run: python scripts/diagnose.py and share the output.")
        return 1

    print(f"  Server READY (PID {process.pid})")
    print(f"  Opening {URL} in your default browser ...")
    webbrowser.open(URL)
    print("  Keep the server window open. Press Ctrl+C there to stop it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
