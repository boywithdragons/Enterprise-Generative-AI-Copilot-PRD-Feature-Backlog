# Enterprise Customer Support AI Copilot — PRD-P01

Portfolio-ready prototype for the PRD: * grounded draft replies, mandatory human approval, PII redaction before the LLM call, an append-only audit trail, and a Team Lead dashboard.

This folder is the **complete GitHub package**. Push its contents to the root of a repository — there are no hidden dependencies on the parent `Work` folder.

## Two ways to view it

### 1. Public GitHub Pages link (no Python, no backend)

`index.html` is a self-contained static demo generated from the real Python pipeline. It embeds synthetic tickets, policy-grounded suggestions and seeded dashboard metrics, and switches itself into "static demo" mode whenever it is not served from local loopback.

To publish:

1. Push the contents of this folder to the repository root.
2. In GitHub: **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/ (root)` → Save**.
3. Open `https://<your-username>.github.io/<your-repository>/`.

Cloned/downloaded repositories can also double-click `index.html`; it works from `file://`.

### 2. Local interactive demo (zero installs, no PowerShell)

Requires only Python 3.10+. The standard library is enough — no `pip`, `npm`, API key or network access.

```bash
python scripts/run_demo.py
```

The launcher clears stale servers, waits for the health check, then opens `http://127.0.0.1:8000/` in your browser. Keep the server window open; press `Ctrl+C` there to stop it.

Manual start is equally valid:

```bash
python app/backend/standalone_server.py --port 8000
# open http://127.0.0.1:8000/  (or http://localhost:8000/)
```

On Windows, if `python` opens the Store, use the `py -3` prefix instead.

## What you can demonstrate

| Flow | Where |
|---|---|
| Select a ticket and generate a grounded draft with citation | Agent Console tab |
| See PII masked before generation (`POL…`, `ACC…`, email, phone, person, address) | Ticket view + terminal redaction demo |
| Low-confidence ticket routes to manual fallback | Ticket `#1047` |
| Approve / edit / reject — nothing is sent without a human action | Suggestion panel |
| KPIs, guardrails, per-category overrides, and recent audit events | Team Lead Dashboard tab |
| Append-only SQLite audit log | `app/backend/services/audit.py` |

All data is synthetic and fictional. No real customer information is included.

## Repository map

| Path | Purpose |
|---|---|
| `index.html` | Generated self-contained demo for GitHub Pages / `file://` |
| `app/frontend/standalone.html` | Source UI for the local stdlib server |
| `app/frontend/react/` | Optional React/Vite console source |
| `app/backend/standalone_server.py` | Zero-dependency server (primary demo entry point) |
| `app/backend/main.py` | Optional FastAPI entry point |
| `app/backend/services/` | Shared PII, retrieval, LLM, audit, metrics and pipeline logic |
| `app/backend/data/` | Synthetic policies and tickets (DB created at runtime) |
| `docs/PRD_Customer_Support_AI_Copilot.md` | Source PRD |
| `docs/Architecture_Diagram.md` / `.svg` | System architecture |
| `docs/Figma_Wireframes.md` / `.svg` | UI wireframes |
| `docs/Dependency_Fix_Guide.md` | Dependency fallbacks and troubleshooting |
| `docs/ENVIRONMENT.md` | Every prerequisite, environment variable and known limitation |
| `docs/VERIFICATION.md` | Latest end-to-end verification record (commands, results, caveats) |
| `Feature_Backlog_RICE.csv` / `.xlsx` | RICE-scored backlog from PRD §11 |
| `scripts/` | Python-only launcher, diagnostic, static build and audits |
| `.github/workflows/validate.yml` | CI validation on every push / PR |

## Verify it

```bash
python scripts/audit_package.py        # structure, syntax, static demo, tests, live API
python scripts/diagnose.py             # listeners, DNS, HTTP probes
python -m unittest discover -s app/backend/tests -v
```

With a server already running, the standalone contract audit adds error-path checks:

```bash
python scripts/audit_standalone.py http://127.0.0.1:8000
```

The optional FastAPI audit needs the packages in `app/backend/requirements.txt`:

```bash
python scripts/audit_api.py
```

After editing the UI or pipeline, regenerate the public demo:

```bash
python scripts/build_static_demo.py
python scripts/audit_package.py
```

Last verified: **1 December 2026** — 11/11 unit tests, 31/31 package checks,
clean-room copy, FastAPI path and a React production build. See
[`docs/VERIFICATION.md`](docs/VERIFICATION.md) for details and known caveats.

To regenerate the RICE workbook from its CSV:

```bash
python scripts/generate_rice_xlsx.py
```

## Optional live LLM mode

Default is deterministic mock mode. To use OpenAI instead:

```bash
# set OPENAI_API_KEY=... and USE_MOCK_LLM=false in your environment first
python app/backend/standalone_server.py --port 8000
```

Never commit API keys. Presidio/PII extraction is optional; six regex recognisers are always applied as a fallback.

For the complete variable list (thresholds, token budget, DB path, cost
assumptions), see [`docs/ENVIRONMENT.md`](docs/ENVIRONMENT.md). No credentials
are needed for the default mock demo.

## Notes for reviewers

- The zero-dependency server binds a dual-stack listener so both `localhost` (`::1`) and `127.0.0.1` work on Windows.
- `Error Code: -102` means nothing was listening at the URL at that moment. Run `python scripts/diagnose.py` and keep the server terminal open.
- RICE score `20.0` for PII redaction middleware is preserved as stated in the PRD; the workbook flags that the supplied inputs calculate to `18.0`.
- Metrics are derived from seeded synthetic events; they are not claimed as measured production results.
- `index.html` is a generated snapshot: rebuilding it refreshes timestamps and mock latencies, so byte-for-byte equality is not expected.
- Authentication, rate limiting and an API gateway are target design in the architecture diagram, not implemented in the demo server.

## License

MIT — see [`LICENSE`](LICENSE).
