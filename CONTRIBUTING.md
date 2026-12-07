# Contributing

This is a portfolio prototype. The package is intentionally dependency-free by default.

## Before proposing a change

1. Make the change with the Python standard library only where possible.
2. If you change `app/frontend/standalone.html` or any file under `app/backend/services/`, regenerate the public demo:
   ```bash
   python scripts/build_static_demo.py
   ```
3. Audit the whole package:
   ```bash
   python scripts/audit_package.py
   ```

## Review checklist

- No real customer data, API keys, tokens or credentials in any committed file.
- Synthetic fixtures stay under `app/backend/data/`.
- Both `localhost` and `127.0.0.1` remain reachable from the stdlib server.
- The approval gate, PII gate, fallback path and audit trail keep working.
- `index.html` remains self-contained (no external script, stylesheet or font).

## Optional full stack

FastAPI and React source are included for reviewers who want the production-shaped path. Install their dependencies only in a virtual environment, and never commit that environment.
