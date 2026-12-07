# Dependency & Environment Fix Guide

Companion to [`PRD_Customer_Support_AI_Copilot.md`](PRD_Customer_Support_AI_Copilot.md) and [`../README.md`](../README.md). This package is designed to be demonstrable even when dependencies cannot be installed. Use the zero-dependency path whenever the full stack is blocked.

All commands below use plain `python` from a terminal — no PowerShell scripts are required. On Windows, replace `python` with `py -3` if the Store alias shadows the real interpreter.

| ID | Dependency / risk | Blocks | Fallback |
|---|---|---|---|
| D-01 | Python 3.10+ runtime | Backend | None needed; stdlib server requires no packages |
| D-02 | `pip` / virtualenv | Installing FastAPI, OpenAI SDK | `python scripts/run_demo.py` + mock LLM |
| D-03 | Presidio wheels + spaCy model | Native PII detection | Regex recognisers in `services/pii.py` (six PRD entity types) |
| D-04 | OpenAI API key + network egress | Live LLM calls | `USE_MOCK_LLM=true` (default) |
| D-05 | Firm-specific policy/account recognisers | Full PII coverage | Regex patterns already implemented; validate on 100 synthetic tickets before any pilot |
| D-06 | Node 20+ / npm | React frontend | `index.html` or `app/frontend/standalone.html` |

---

## 1. Fastest working demo (no installs)

From the repository root (the folder containing `README.md`):

```bash
python scripts/run_demo.py
```

Or start the server directly:

```bash
python app/backend/standalone_server.py --port 8000
```

Then open `http://127.0.0.1:8000/`. The launcher already opens it for you.

If Python prints `Could not find platform independent libraries <prefix>`, that warning is harmless for these scripts. Missing `pip` is also fine: the stdlib server and test suite do not need it.

---

## 2. Python not found or wrong version

Check the interpreter:

```bash
python --version
where python
py --version
```

Use `py -3` as the prefix on Windows if `python` opens the Store:

```bash
py -3 scripts/run_demo.py
py -3 -m unittest discover -s app/backend/tests -v
```

---

## 3. `pip` missing

**Symptom:** `python -m pip --version` → `No module named pip`.

Options, in order of preference:

1. **Skip it.** Nothing in the acceptance demonstration requires pip.
2. Bootstrap pip for that interpreter:
   ```bash
   py -3 -m ensurepip --upgrade
   py -3 -m pip --version
   ```
3. If `ensurepip` is unavailable, install Python from the official installer or use an approved internal mirror for `get-pip.py`.

Do not install packages globally into a corporate Python install. Use a virtual environment:

```bash
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r app/backend/requirements.txt
```

On macOS/Linux use `. .venv/bin/activate` instead.

---

## 4. Presidio / spaCy installation issues (D-03, D-05)

**Symptoms:** wheel build failures on Python 3.13/3.14, `Microsoft Visual C++ 14.0 is required`, or `spaCy model 'en_core_web_lg' not found`.

1. Upgrade packaging tools first:
   ```bash
   python -m pip install -U pip setuptools wheel
   python -m pip install presidio-analyzer presidio-anonymizer
   ```
2. Install a small model if needed:
   ```bash
   python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
   ```
3. If a wheel is unavailable, **do not downgrade the whole environment for a portfolio demo**. `services/pii.py` detects Presidio at import time and falls back to regex recognisers automatically; the server terminal prints the active engine. A first-run spaCy model download (~400 MB) can make the first suggestion exceed the 2-second gate and fall back; repeat the request after the model is cached.
4. Before any real pilot, validate firm-specific policy/account patterns on 100 synthetic tickets. Failure is a no-launch condition (PRD risk R-01).

---

## 5. OpenAI API / network issues (D-04)

| Symptom | Fix |
|---|---|
| 401 | Check the `OPENAI_API_KEY` environment variable; never hardcode it. |
| 429 | Reduce concurrency at the gateway; the mock path needs no quota. |
| Timeout > 2.0 s | Expected: the response handler triggers manual fallback (FR-05), not an error page. |
| TLS / proxy | Confirm corporate egress rules with IT Security. For data residency (Q-03), use approved Azure OpenAI and obtain Legal sign-off. |
| No key at all | Keep `USE_MOCK_LLM=true`. The JSON contract, confidence tiers and audit trail are unchanged. |

---

## 6. Node / Vite frontend issues (D-06)

The React console is optional. The static and stdlib UIs need no Node.

```bash
node --version
npm --version
cd app/frontend/react
npm ci
npm run dev
```

| Symptom | Fix |
|---|---|
| `EADDRINUSE:8000` | Stop the backend, or run it on another port and update `vite.config.js`. |
| `EADDRINUSE:5173` | `npm run dev -- --port 5174` |
| API 404 from browser | Backend must be running; Vite proxies `/api` → `http://localhost:8000`. |
| Blank screen | Use `index.html` or the stdlib UI — neither needs a build step. |

---

## 7. Port and browser checklist

1. Run `python scripts/diagnose.py`. It reports listeners, `localhost` resolution and HTTP probes for `localhost`, `127.0.0.1` and `::1`.
2. If port 8000 is busy, use another port:
   ```bash
   python app/backend/standalone_server.py --port 8080
   ```
   Then open `http://127.0.0.1:8080/`.
3. `Error Code: -102` / `ERR_CONNECTION_REFUSED` means nothing answered at that URL at that moment. Keep the server terminal open and refresh the tab.
4. If the browser is not on the same machine or network namespace, use a LAN URL printed by the server instead of `localhost`.
5. No inbound firewall rule is needed for local loopback use.

---

## 8. Regenerating generated files

```bash
python scripts/build_static_demo.py      # rebuild index.html from current UI + pipeline
python scripts/generate_rice_xlsx.py     # rebuild the workbook from the CSV
python scripts/seed_audit.py             # seed deterministic synthetic audit events
```

The RICE script validates every score against the formula. Known mismatch: PRD §11 states `20.0` for PII redaction middleware while the inputs give `18.0` — retained as stated and flagged in the workbook's **Formula Check** column pending PM correction.

---

## 9. Data files and reset

- Synthetic corpus: [`../app/backend/data/policies.json`](../app/backend/data/policies.json)
- Synthetic tickets: [`../app/backend/data/tickets.json`](../app/backend/data/tickets.json) (fictional PII for redaction tests)
- Audit DB: created on first run at `../app/backend/data/copilot_audit.db` and ignored by Git

Reset demo metrics with either:

```bash
python scripts/seed_audit.py --reset
```

or use the **Reset demo** action in the dashboard/UI. In production, deletion requires two-party authorisation and a deletion event (PRD §14.1).

---

## 10. Pre-pilot sign-off (not claimed by this portfolio project)

- [ ] Presidio custom recognisers validated on 100 synthetic tickets (R-01)
- [ ] Data residency decision recorded (Q-03 → Azure OpenAI if India/EU required)
- [ ] Load test at 500 concurrent sessions passed (NFR-07)
- [ ] Legal sign-off on 7-year retention (Q-05) and ISO 27001 handling
- [ ] Security review: zero Critical/High findings (AC-01)
- [ ] Existing console stack confirmed (Q-04) before React panel integration
