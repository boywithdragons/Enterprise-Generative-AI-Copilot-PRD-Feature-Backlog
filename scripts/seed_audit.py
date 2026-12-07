#!/usr/bin/env python3
"""Seed deterministic, synthetic demo audit events (Python standard library only).

    python scripts/seed_audit.py
    python scripts/seed_audit.py --reset

The database is created at runtime and is ignored by Git. No real customer data
is written.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BACKEND = os.path.join(ROOT, "app", "backend")
sys.path.insert(0, BACKEND)

from services import audit, seed  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed the demo audit database")
    parser.add_argument("--reset", action="store_true",
                        help="clear local demo events before seeding")
    args = parser.parse_args()

    if args.reset:
        audit.reset_demo_data()
        print("  Local demo events cleared.")

    inserted = seed.seed_if_empty()
    print(f"  Seeded        : {'yes' if inserted else 'no (existing events kept)'}")
    print(f"  Audit events  : {audit.total_events()}")
    print(f"  Database      : {audit.settings.db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
