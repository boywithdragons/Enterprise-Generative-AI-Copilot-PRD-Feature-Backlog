# Environment, credentials and prerequisites

This page lists **every** prerequisite and switch used by the prototype. The
default demo needs none of the optional items.

## 1. What is required

| Mode | Required | Not required |
|---|---|---|
| **Static GitHub Pages / `file://` demo** (`index.html`) | Any modern browser | Python, Node, API key, network |
| **Local interactive demo** (`python scripts/run_demo.py` or `python app/backend/standalone_server.py`) | Python **3.10+** on PATH (Windows: `python` or `py -3`) | `pip`, `npm`, API key, network, database install |
| **React console** (optional) | Node **18+** and npm, plus the local Python server on port 8000 | Python packages, API key |
| **FastAPI entry point** (optional) | Python packages from `app/backend/requirements.txt` | React |
| **Live OpenAI mode** (optional) | `openai` package, `OPENAI_API_KEY`, outbound HTTPS | — |

The local server creates `app/backend/data/copilot_audit.db` at runtime and seeds
it with synthetic events. The DB is intentionally git-ignored; the repository
ships without it.

## 2. Environment variables

All variables are read **once when Python starts** (`app/backend/config.py`).
Set them before launching the server or running an audit. Unset means "use the
default".

| Variable | Default | Purpose | Needed? |
|---|---|---|---|
| `PORT` | `8000` | Port used by `standalone_server.py` / `run_demo.py` | No |
| `USE_MOCK_LLM` | `true` | `true` = deterministic offline drafts. `false` = real OpenAI calls | Only for live mode |
| `OPENAI_API_KEY` | empty | Credential for live chat/embeddings calls | **Only** if `USE_MOCK_LLM=false` or `USE_EMBEDDINGS=true` |
| `OPENAI_BASE_URL` | empty | OpenAI-compatible/Azure endpoint override | No |
| `MODEL` | `gpt-4o-mini` | Model name shown in the API and used for live calls | No |
| `USE_EMBEDDINGS` | `false` | `true` = call `text-embedding-3-small` (network + key) | No |
| `CONFIDENCE_THRESHOLD` | `0.70` | Below this, no draft is shown; manual fallback instead | No |
| `HIGH_CONFIDENCE` | `0.85` | Intended "high" tier cut-off (see limitations) | No |
| `LATENCY_CEILING_S` | `2.0` | Drafts slower than this fall back to manual review | No |
| `MAX_TOKENS` | `1200` | Hard prompt token budget (PRD NFR-03) | No |
| `MAX_OUTPUT_TOKENS` | `300` | Live-model completion cap | No |
| `TOP_K` | `3` | Number of policy chunks retrieved | No |
| `TEMPERATURE` | `0` | Live-model temperature | No |
| `COST_PER_1K_INPUT` / `COST_PER_1K_OUTPUT` | `0.00015` / `0.0006` | Assumption used for the cost KPI; not a measured price | No |
| `AUDIT_DB_PATH` | `app/backend/data/copilot_audit.db` | SQLite audit file; absolute path or bare filename both work | No |
| `BASELINE_RESPONSE_HOURS` | `48` | Baseline used for the response-time KPI | No |
| `P95_TARGET_S` | `1.8` | Documented latency target (see limitations) | No |

**Never commit a real `OPENAI_API_KEY` or a `.env` file.** Both are excluded by
`.gitignore`.

## 3. Exact setup commands (Windows PowerShell)

```powershell
# A. Zero-install demo
cd "<repo root>"
python scripts/run_demo.py
# open http://127.0.0.1:8000

# B. Unit tests (no server needed)
cd "<repo root>\app\backend"
python -m unittest discover -s tests -v

# C. Full package audit (starts its own server on a free port)
cd "<repo root>"
python scripts/audit_package.py

# D. Optional React console — needs npm registry on first install
cd "<repo root>\app\frontend\react"
npm ci
npm run dev
# open http://localhost:5173  (Vite proxies /api to port 8000)

# E. Optional FastAPI path
cd "<repo root>"
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r app\backend\requirements.txt
cd app\backend
python -m uvicorn main:app --reload --port 8000

# F. Optional live LLM (set BEFORE starting the backend)
$env:OPENAI_API_KEY = "sk-..."
$env:USE_MOCK_LLM   = "false"
```

If `python` opens the Microsoft Store, replace it with `py -3`.

## 4. External access and data handling

- Default mock mode makes **no outbound calls**. There are no CDNs, remote
  fonts, images or scripts in `index.html` or `standalone.html`.
- `npm ci` downloads packages from `registry.npmjs.org` on first install only.
- Live mode sends **redacted** ticket text plus policy excerpts to OpenAI; a
  missing model/spaCy resource silently falls back to regex PII detection.
- Installing the full `requirements.txt` can trigger a one-time `en_core_web_lg`
  spaCy model download (~400 MB) when Presidio first initialises. The first
  suggestion after that download can exceed the 2-second latency gate and fall
  back to manual review; rerun the request/audit once the model is cached.
  Default mock mode never triggers this.
- The SQLite DB is append-only at the application layer. `/api/demo/reset`
  intentionally clears it for demos; do not expose the demo server publicly.
- The stdlib server binds a dual-stack listener (`::` / `0.0.0.0`) and sets
  permissive CORS so `localhost` and `127.0.0.1` both work. Treat it as a local
  demo only — no auth, no rate limiting.

## 5. Known limitations to be aware of

1. `index.html` is a **snapshot**: regenerating it changes seeded timestamps and
   measured mock latencies. CI rebuilds and audits it but deliberately does not
   enforce a byte-for-byte diff.
2. `HIGH_CONFIDENCE` and `P95_TARGET_S` are documented but not yet wired into
   tier/latency decisions; tier thresholds are currently fixed in
   `models.py`.
3. The React `dist/` build is not served by either backend; use Vite dev or a
   separate static host.
4. `POST /api/actions` validates the action name but does not require a prior
   available suggestion. The approval gate is demonstrated in the UI/pipeline,
   not enforced as a API-level state machine.
5. `/api/demo/reset` clears audit rows but not the in-memory ticket status;
   restart the server for a fully fresh UI.
6. The UI shows a `≤ 15%` fallback target while the backend guardrail uses
   `≤ 25%`. The backend value is the PRD-aligned one.
7. Audits and tests assume mock mode; run them with `USE_MOCK_LLM=true`.

More diagnostics are in [`Dependency_Fix_Guide.md`](Dependency_Fix_Guide.md).
