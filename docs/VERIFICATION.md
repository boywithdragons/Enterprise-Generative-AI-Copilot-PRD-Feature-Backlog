# Verification record

Latest end-to-end check: **1 December 2026**.

This file records what was actually executed, so reviewers can tell the
difference between "documented" and "verified". Re-run the commands after any
change and update the date.

## Environment

| Item | Value |
|---|---|
| OS | Windows |
| Python | 3.14.6 |
| Node / npm (optional React path) | 24.17.0 / 11.13.0 |
| Default mode | Mock LLM, regex PII fallback |
| Optional FastAPI check | FastAPI 0.165.0, uvicorn 0.55.0 (temporary venv) |

## Results

| Check | Command | Result |
|---|---|---|
| Unit tests | `python -m unittest discover -s app/backend/tests -v` | 11 tests, **OK** |
| Package audit | `python scripts/audit_package.py` | **31 checks passed, 0 failures** |
| Clean-room package audit | Same command on a copy in a temp directory with no parent `Work/` folder | **31 checks passed, 0 failures** |
| Standalone API audit | Server running, `python scripts/audit_standalone.py http://127.0.0.1:8000` | 0 failures (dual-stack, 404s, malformed JSON, invalid action, CORS, reset) |
| Static demo | Inspect `index.html` | No external scripts, stylesheets, fonts or images; demo data embedded |
| LinkedIn preview parity | SHA-256 compare | `LinkedIn/Previews/Static_Demo.html` is byte-identical to `index.html` |
| FastAPI path | `uvicorn main:app` in a temp venv | Health ok; 8 tickets; `#1042` → 0.73 medium with citation; `#1047` fallback; approve → `SENT`; 4 guardrails; UI 200 |
| React build | `npm ci && npm run build` in a temp clean-room copy | 63 packages installed; Vite production build succeeded |
| Secret scan | Search for API keys, private keys and absolute user paths | No findings |
| Raw PII in audit log | Unit test + endpoint inspection | Not present |

## Behaviour verified at the API level

- `GET /api/health` returns `status: ok`, mock mode and the active PII engine.
- `GET /api/tickets` returns 8 synthetic tickets.
- `POST /api/suggestions {"ticket_id":"1042"}` returns an available draft,
  confidence `0.73`, tier `medium`, and a Gold Health Plan Policy v3 citation.
- `POST /api/suggestions {"ticket_id":"1047"}` returns `available: false`,
  reason `confidence_below_threshold`, with fallback keywords.
- `POST /api/actions` with `approve` returns status `SENT` and logs one event.
- Invalid action names return HTTP 400 (stdlib server) or 422 (FastAPI).
- `GET /api/dashboard` returns four guardrails and metrics derived from events.
- `GET /api/audit` returns append-only events.
- `POST /api/demo/reset` clears and reseeds demo data.

## Known limitations confirmed

- The dashboard is seeded; it is not production measurement.
- Cost uses assumed token pricing.
- Auth, rate limiting and the API gateway are target design only.
- The UI fallback-rate target is aligned with the backend guardrail (`≤ 25%`, PRD-aligned).
- Presidio and spaCy were not installed for this run; the regex fallback covers
  all six entity classes. The full optional dependency path is environment-
  dependent and may need Python 3.11/3.12.
- On the machine used for verification, `C:\Python314` was missing its `Lib`
  directory, producing a harmless `Could not find platform independent
  libraries <prefix>` startup warning. Imports and all checks still passed via a
  second Python installation. A clean python.org install removes the warning.

## Reproduce it

```bash
python -m unittest discover -s app/backend/tests -v
python scripts/audit_package.py
python app/backend/standalone_server.py --port 8000
python scripts/audit_standalone.py http://127.0.0.1:8000
```
