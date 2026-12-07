# System Architecture — Enterprise Customer Support AI Copilot

Derived from PRD-P01-v1.0 §12 (System Architecture) and §13 (Data Strategy & Privacy).
Vector version: [`Architecture_Diagram.svg`](Architecture_Diagram.svg).

> **Prototype scope note:** the diagram shows the production target. The shipped
> demo implements the routes, PII gate, retrieval, prompt budget, human approval
> and append-only audit log. Authentication, rate limiting and an API gateway
> are **target design only** — `app/backend/main.py` currently adds permissive
> CORS for local demonstration. The confidence/fallback gate lives in
> `services/pipeline.py`, not in `services/llm.py`.

---

## 1. High-level component flow

```mermaid
flowchart TD
    subgraph CONSOLE["AGENT CONSOLE (existing support UI + embedded React panel)"]
        T["Ticket View<br/>#12345 · Claim · redacted text"]
        P["AI Suggestion Panel<br/>draft · badge · citation<br/>[Approve] [Edit] [Reject]"]
        M["Manual Review Queue<br/>pre-filled keyword search"]
    end

    T -->|"HTTPS · ticket open/assign"| GW
    P -->|"HTTPS · agent action"| GW
    M -->|"HTTPS · manual response"| GW

    subgraph BACKEND["API GATEWAY — FastAPI (auth · rate limit · logging)"]
        GW["/api/suggestions · /api/actions<br/>/api/dashboard · /api/audit"]
    end

    GW --> PII["PII REDACTION SERVICE<br/>Presidio + custom regex<br/>names · email · phone ·<br/>policy no. · account no. · address"]
    GW --> RET["POLICY RETRIEVAL SERVICE<br/>BM25 keyword + optional embeddings<br/>top 3 chunks + source metadata"]

    PII --> PC["PROMPT CONSTRUCTOR<br/>system prompt + 3 chunks + redacted ticket<br/>hard cap: 1,200 tokens"]
    RET --> PC
    PC --> LLM["OPENAI GPT-4o mini<br/>temperature 0 · max output 300<br/>JSON: draft, confidence, source<br/>(mock mode available)"]

    LLM --> RH["RESPONSE HANDLER<br/>validate JSON · read confidence<br/>check 2.0 s latency ceiling"]

    RH -->|"confidence ≥ 0.70 and ≤ 2.0 s"| P
    RH -->|"confidence < 0.70 or timeout"| M

    P --> AUDIT
    M --> AUDIT
    AUDIT[("APPEND-ONLY AUDIT LOG<br/>ticket_id · agent_id · action · diff<br/>confidence · source · model · latency<br/>→ PostgreSQL / warehouse")]

    AUDIT --> DASH["TEAM LEAD DASHBOARD<br/>assist rate · override rate · CSAT<br/>fallback rate · cost / resolution"]
    DASH --> VP["VP Customer Success<br/>go / no-go decision"]
```

---

## 2. Request sequence — suggestion to sent response

```mermaid
sequenceDiagram
    participant A as Agent console
    participant G as API gateway
    participant R as PII + retrieval
    participant L as GPT-4o mini (or mock)
    participant D as Audit store

    A->>G: POST /api/suggestions {ticket_id}
    G->>R: redact(ticket) + retrieve(top 3)
    R-->>G: redacted text + chunks + source metadata
    G->>G: construct prompt (≤ 1,200 tokens)
    G->>L: chat.completions (temp 0, max 300)
    L-->>G: JSON {draft, confidence, source}
    alt confidence ≥ 0.70 and latency ≤ 2.0 s
        G->>D: log(suggestion_generated)
        G-->>A: draft + badge + citation
        A->>A: agent reads, then Approve / Edit / Reject
        A->>G: POST /api/actions {action, edited_response?, reason?}
        G->>D: log(action, edit_diff, timestamp, agent_id)
        G-->>A: response marked SENT
    else low confidence or timeout
        G->>D: log(fallback_triggered)
        G-->>A: "Manual response required" + keywords
    end
```

**Invariant (FR-02):** the only code path that marks a ticket as responded is `/api/actions` with an explicit `approve | edit | reject` action. The console cannot send from the suggestion panel itself.

---

## 3. Component responsibilities

| Component | Technology (PRD §12.2) | Responsibility | Prototype implementation |
|---|---|---|---|
| Agent console UI | React, embedded panel | Ticket view, suggestion panel, approval buttons, dashboard | `app/frontend/react/src/` + zero-build `standalone.html` |
| API gateway | FastAPI (Python) | Auth hook, rate limiting, request logging, routing | `app/backend/main.py`; stdlib twin in `standalone_server.py` |
| PII redaction | Microsoft Presidio | Detect + anonymise six entity classes before external calls | `services/pii.py`: Presidio when installed, regex fallback otherwise |
| Policy retrieval | BM25 + optional OpenAI embeddings | Hybrid top-3 chunk retrieval with page/section metadata | `services/retrieval.py` over `data/policies.json` |
| Prompt constructor | Python | System prompt + chunks + redacted ticket, ≤ 1,200 tokens | `services/llm.py::build_messages` |
| LLM | GPT-4o mini, temperature 0 | Grounded JSON draft with confidence and source | `services/llm.py`: real OpenAI path + deterministic mock path |
| Response handler | Python | Threshold gate, JSON validation, latency ceiling | `services/llm.py` + `main.py` |
| Audit store | PostgreSQL (append-only) | 7-year retention, tamper-evident events | `services/audit.py` on SQLite with triggers blocking UPDATE/DELETE |
| Dashboard | Existing BI (Metabase) | Daily batch metrics for Team Lead / VP | `/api/dashboard` + React dashboard tab |

---

## 4. Data flow and trust boundaries

```
 Customer ticket (raw, contains PII)
        │
        │  TRUST BOUNDARY 1 — internal support system
        ▼
 PII redaction → [names, emails, phone, policy no., account no., addresses removed]
        │
        │  TRUST BOUNDARY 2 — redacted payload only crosses to external API
        ▼
 OpenAI GPT-4o mini  (no raw PII; logged model version + token count)
        │
        ▼
 Response handler → suggestion + metadata
        │
        ▼
 Audit log (structured JSON, no raw PII) ──► warehouse ──► dashboard
        │
        └── raw ticket with PII remains ONLY in the existing support system
```

| Entity | Recogniser | Demo fixture example |
|---|---|---|
| Person name | NLP-based (Presidio) / token pattern | "John Smith" |
| Email | Regex | `john@example.com` |
| Phone | Regex | `+91-99999-99999` |
| Policy number | **Custom regex** (D-05) | `POL-2024-00123` |
| Postal address | NLP-based | "12 Main Street, Mumbai" |
| Account number | **Custom regex** (D-05) | `ACC-456789` |

Retention: raw ticket → existing system policy; audit events → 7 years (confirm with Legal, Q-05); redacted debug text → 90 days; model call logs → 1 year.

---

## 5. Non-functional design decisions

| ID | Requirement | Design response |
|---|---|---|
| NFR-01/02 | P95 ≤ 1.8 s, hard ceiling 2.0 s | Time every stage; request timer starts at ticket open; > 2.0 s returns fallback state |
| NFR-03 | ≤ 1,200 tokens/query | Count before the call; truncate retrieved chunks if needed; log estimate |
| NFR-04 | 99.5 % uptime business hours | Stateless gateway; API failure hides AI panel without blocking console (NFR-09) |
| NFR-05 | PII never enters LLM API | Redaction is a synchronous gate; mock mode redacts too |
| NFR-06 | ISO 27001-aligned handling | TLS 1.3, SSO/RBAC, secrets manager, encryption at rest for audit store |
| NFR-07 | 500 concurrent sessions | Async gateway; external API concurrency managed at gateway; load test in Phase 0 |
| NFR-08 | Tamper-evident audit | Append-only table + triggers; two-party authorisation for any deletion |
| NFR-09 | Graceful degradation | Any AI error returns `available: false` with manual keywords, never a broken UI |

---

## 6. Deployment view (MVP assumption)

```mermaid
flowchart LR
    subgraph CORP["Corporate network / VPC"]
        C[Agent browser] --> G[FastAPI gateway]
        G --> S[Presidio + retrieval + audit]
        S --> DB[(PostgreSQL<br/>audit + metrics)]
        S --> IDX[(Policy document index<br/>weekly re-index)]
        D[Team Lead BI] --> DB
    end
    G -->|"TLS 1.3 · redacted payload"| O[OpenAI API<br/>or Azure OpenAI region TBD]
```

**Open decisions blocking production:** data residency (Q-03), existing console stack (Q-04), retention period (Q-05), manager override for high-priority tickets (Q-06), policy document format (Q-07). See PRD §19.

---

## 7. Traceability

| PRD section | Diagram coverage |
|---|---|
| §7 MVP scope | All 8 MVP features appear as components or endpoints |
| §8 FR-01…FR-07 | Section 2 sequence + Section 3 table |
| §9 NFR-01…NFR-09 | Section 5 |
| §10 AI/LLM requirements | LLM node + prompt constructor + temperature/metadata notes |
| §12 System architecture | Sections 1–3, 6 |
| §13 Data strategy/privacy | Section 4 |
