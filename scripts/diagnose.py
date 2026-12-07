#!/usr/bin/env python3
"""Network diagnostic for the demo (no PowerShell needed).

    python scripts/diagnose.py

Reports listeners, localhost resolution, local IPv4 addresses and HTTP probes
for every loopback address. Share the full output if a browser still shows
"Error Code: -102" / ERR_CONNECTION_REFUSED.
"""
from __future__ import annotations

import os
import platform
import socket
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

PORT = int(os.getenv("PORT", "8000"))


def listeners(port: int) -> list[str]:
    if os.name == "nt":
        try:
            output = subprocess.run(
                ["netstat", "-ano", "-p", "TCP"],
                capture_output=True, text=True, timeout=15,
            ).stdout
        except Exception:
            return []
        return [
            f"{parts[1]} PID={parts[4]}"
            for line in output.splitlines()
            for parts in [line.split()]
            if len(parts) >= 5 and parts[1].endswith(f":{port}")
            and parts[3].upper() == "LISTENING"
        ]

    found: list[str] = []
    for port_check in (f":{port}",):
        try:
            result = subprocess.run(
                ["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"],
                capture_output=True, text=True, timeout=10,
            )
            found = [line.strip() for line in result.stdout.splitlines()
                     if port_check in line]
        except FileNotFoundError:
            pass
    return found


def probe(url: str) -> None:
    try:
        with urlopen(url, timeout=4) as response:
            print(f"  OK    {url} -> HTTP {response.status}")
    except (HTTPError, URLError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        print(f"  FAIL  {url} -> {reason}")


def main() -> int:
    print("== Copilot demo diagnostic ==")
    print(f"  Python  : {sys.version.split()[0]}")
    print(f"  Platform: {platform.platform()}")
    print(f"  Working : {os.getcwd()}")

    print("\n-- listeners on port %d --" % PORT)
    found = listeners(PORT)
    print("\n".join(f"  {item}" for item in found) if found else "  NONE")

    print("-- localhost resolution --")
    try:
        for info in socket.getaddrinfo("localhost", PORT, proto=socket.IPPROTO_TCP):
            print(f"  {socket.AddressFamily(info[0]).name:10} {info[4][0]}")
    except OSError as exc:
        print(f"  ERROR: {exc}")

    print("-- non-loopback IPv4 addresses --")
    addresses: list[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            address = info[4][0]
            if address != "127.0.0.1" and not address.startswith("169.254.") \
                    and address not in addresses:
                addresses.append(address)
    except OSError:
        pass
    # Outbound-interface address, useful if a browser runs outside this PC.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            outbound = sock.getsockname()[0]
            if outbound not in addresses and not outbound.startswith("169.254."):
                addresses.append(outbound)
    except OSError:
        pass
    print("\n".join(f"  http://{address}:{PORT}" for address in addresses)
          if addresses else "  NONE")

    print("-- HTTP probes --")
    for host in ("localhost", "127.0.0.1", "[::1]"):
        probe(f"http://{host}:{PORT}/api/health")

    print()
    if not found:
        print("VERDICT: no server is listening. Start it with: python scripts/run_demo.py")
    else:
        print("VERDICT: a server is listening. If your browser still shows -102,")
        print("         it is running in a different network context. Use a LAN URL above.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
