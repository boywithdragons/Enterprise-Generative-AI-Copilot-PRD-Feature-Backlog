# Product Requirements Document
## Enterprise Customer Support AI Copilot
### P-01 · Foundational Portfolio Project

---

| Field | Detail |
|---|---|
| **Document ID** | PRD-P01-v1.0 |
| **Product Name** | Enterprise Customer Support AI Copilot |
| **Author** | Aditya Kumar — AI Product Manager |
| **Status** | Draft → Review → Approved |
| **Version** | 1.0 |
| **Created** | December 2026 |
| **Last Updated** | December 2026 |
| **Target Roles Demonstrated** | AI Product Manager · GenAI/LLM PM · Enterprise AI Product Owner · AI Product Growth & GTM Manager |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Product Vision & Goals](#3-product-vision--goals)
4. [User Research & Personas](#4-user-research--personas)
5. [Jobs-to-be-Done](#5-jobs-to-be-done)
6. [Stakeholder Map & RACI](#6-stakeholder-map--raci)
7. [Scope: MVP, Stretch & Non-Goals](#7-scope-mvp-stretch--non-goals)
8. [Functional Requirements](#8-functional-requirements)
9. [Non-Functional Requirements](#9-non-functional-requirements)
10. [AI/LLM Specific Requirements](#10-aillm-specific-requirements)
11. [Feature Backlog & RICE Prioritisation](#11-feature-backlog--rice-prioritisation)
12. [System Architecture](#12-system-architecture)
13. [Data Strategy & Privacy](#13-data-strategy--privacy)
14. [Security & Compliance](#14-security--compliance)
15. [Success Metrics & KPIs](#15-success-metrics--kpis)
16. [Acceptance Criteria](#16-acceptance-criteria)
17. [Launch & Rollout Plan](#17-launch--rollout-plan)
18. [Risks & Mitigations](#18-risks--mitigations)
19. [Open Questions & Assumptions](#19-open-questions--assumptions)
20. [Appendix](#20-appendix)

---

## 1. Executive Summary

Customer support teams at enterprise insurance firms handle tens of thousands of tickets per month. Agents spend up to 40 % of their working time manually searching internal policy wikis to draft responses — a process that is slow, inconsistent, and error-prone. When a generic chatbot is introduced, it hallucinate policy details and erodes agent and customer trust.

This PRD specifies an **AI-assisted drafting copilot** embedded directly in the existing support console. The copilot surfaces the most relevant policy excerpt for each incoming ticket, generates a draft response grounded in that excerpt, presents it to the agent with a confidence score, and requires explicit human approval before the response is sent. The agent retains full control at every step.

The MVP targets a **40 % reduction in mean first-response time** and a **CSAT score ≥ 4.3/5** on AI-assisted tickets within a 90-day post-launch measurement window, while maintaining zero PII leakage incidents and an override rate ≤ 25 %.

---

## 2. Problem Statement

### 2.1 Context

A 500-person insurance firm's customer support team receives over 10,000 support tickets per month. Policy documentation is stored across multiple internal wikis, SharePoint folders, and PDF repositories — collectively over 15,000 documents totalling several hundred thousand pages.

### 2.2 Current Pain Points

| Pain Point | Evidence (Assumption) | Business Impact |
|---|---|---|
| Agents spend ~40 % of time on internal search | Assumed from industry benchmark; to be validated in pilot | High cost per resolution |
| Average first-response time: 48 hours | Assumed baseline; to be measured pre-launch | Customer dissatisfaction, churn risk |
| Inconsistent policy interpretation across agents | Assumed; no audit trail of policy version cited | Compliance and legal risk |
| Generic chatbots hallucinate policy details | Observed in prior chatbot pilot (assumed) | Trust erosion, agent resistance |
| No audit trail of which policy informed each response | No current logging | Regulatory risk under insurance compliance frameworks |

> **Disclosure:** Specific figures above are stated assumptions grounded in published industry benchmarks, not measured data from this organisation. A pre-launch baseline measurement period is required to validate each metric before claiming improvement.

### 2.3 Unmet Need

No existing internal tool **simultaneously**:
- Surfaces the exact policy clause most relevant to an incoming ticket
- Generates a draft response grounded in that clause
- Presents the draft with a machine-estimated confidence score
- Requires the agent to explicitly approve, edit, or reject before sending
- Logs every AI suggestion, agent action, and outcome for quality and compliance review

### 2.4 Opportunity

Closing a 40 % response-time gap across 10,000 tickets/month represents significant efficiency gain. Even a conservative 25 % improvement at $X average cost per resolution (to be measured) generates a defensible ROI case for the pilot.

---

## 3. Product Vision & Goals

### 3.1 Vision Statement

> Give every customer support agent an AI co-worker that halves resolution time without introducing policy risk.

### 3.2 Strategic Goals

| Goal | Target | Measurement Window |
|---|---|---|
| Reduce mean first-response time | ≥ 40 % reduction vs baseline | 90 days post-launch |
| Improve CSAT on AI-assisted tickets | ≥ 4.3 / 5.0 | 90 days post-launch |
| Maintain zero PII leakage incidents | 0 incidents | Ongoing |
| Demonstrate cost efficiency | Cost per resolution ≤ $0.08 token spend | 90 days post-launch |

### 3.3 Non-Goals (v1)

The following are **explicitly out of scope** for version 1 to protect focus and feasibility:

- **Fully autonomous ticket closure** — the agent must approve every AI response before sending. Auto-close is a v2 consideration contingent on override rate falling below 10 % and audit approval.
- **Customer-facing AI chat** — this copilot is an internal agent tool only. Customer-facing AI introduces different regulatory and trust requirements.
- **Multilingual support** — English only in v1. Multilingual capability requires separate evaluation, different embedding models, and additional PII handling review.
- **Fine-tuned proprietary model** — v1 uses a commercial API (GPT-4o mini) with RAG-style policy injection. Fine-tuning on proprietary policy data is a v2/v3 consideration.
- **Integration with external CRM systems** — the copilot integrates with the internal support console only. Salesforce / HubSpot integration is a future phase.

---

## 4. User Research & Personas

> **Disclosure:** Personas below are constructed from industry research and stated assumptions. No primary user interviews were conducted for this portfolio project. A validation plan is provided for each assumption.

### 4.1 Primary Persona — Alex, Support Agent

| Attribute | Detail |
|---|---|
| **Role** | Customer Support Agent, Tier 2 |
| **Company size** | 500-person insurance firm |
| **Daily ticket volume** | 20–35 tickets per day |
| **Tech comfort** | Medium — uses Zendesk daily, not technical |
| **Primary frustration** | "I spend half my day ctrl-F-ing through PDFs looking for the right clause" |
| **Core desire** | "Get the right answer fast so I can close tickets and go home on time" |
| **Fear** | "If I send the wrong policy info, the firm is liable" |

**Key assumption to validate:** Agents will trust and use the AI suggestion when it carries a source citation. If the AI cites a policy document and page, agent trust is higher than when no source is shown.

**Validation plan:** 2-week pilot with 10 agents; track approve vs edit vs reject rates segmented by whether a source citation was included.

### 4.2 Secondary Persona — Jordan, Support Team Lead

| Attribute | Detail |
|---|---|
| **Role** | Support Team Lead |
| **Reporting relationship** | Reports to VP Customer Success |
| **Primary concern** | Team SLA compliance and CSAT scores |
| **Secondary concern** | "I need to know if the AI is making the team worse, not just faster" |
| **Core need** | Real-time visibility into AI-assist rate, override rate, and CSAT correlation |

### 4.3 Tertiary Persona — Morgan, VP Customer Success

| Attribute | Detail |
|---|---|
| **Role** | VP Customer Success (Executive Sponsor) |
| **Primary metric** | CSAT, NPS, ticket backlog |
| **Business concern** | Regulatory risk of incorrect AI-generated policy guidance |
| **Decision criteria** | "Show me CSAT doesn't drop and override rate is healthy, then I'll approve the next phase" |

---

## 5. Jobs-to-be-Done

### JTBD Framework

> When [situation], I want to [motivation], so that [outcome].

| # | Situation | Motivation | Desired Outcome | Persona |
|---|---|---|---|---|
| 1 | I receive a complex claim query about a specific policy exclusion | The AI surfaces the exact policy clause with a source citation | I can respond in one click rather than 20 minutes of searching | Alex (Agent) |
| 2 | The AI draft is factually wrong or cites the wrong clause | I can reject the draft and flag the specific failure type | The model improves over time and my manager sees the safety signal | Alex (Agent) |
| 3 | I review my team's weekly performance | I want to see AI-assist rate, override rate, and CSAT segmented by agent | I can identify whether the AI is helping or hurting each individual agent | Jordan (Team Lead) |
| 4 | I evaluate whether to expand the AI rollout | I want a dashboard showing time-to-response trend and cost per resolution | I can make a data-driven go/no-go decision for the next department | Morgan (VP) |
| 5 | I audit an escalated complaint | I want to see exactly which AI suggestion was shown, what the agent did with it, and what policy was cited | I can demonstrate compliance and due diligence to the regulator | Morgan (VP) / Legal |

---

## 6. Stakeholder Map & RACI

| Stakeholder | Role | R | A | C | I |
|---|---|---|---|---|---|
| Product Manager (you) | Product owner; PRD, roadmap, acceptance criteria | ✅ | | | |
| VP Customer Success | Business sponsor; budget authority; go/no-go for pilot | | ✅ | | |
| Support Team Lead | Primary user champion; pilot coordinator | | | ✅ | |
| AI/ML Engineer | Backend LLM integration; Presidio PII redaction; API gateway | ✅ | | | |
| Frontend Engineer | Agent console UI; suggestion panel; approval buttons | ✅ | | | |
| Legal / Compliance | Risk review; ISO 27001 alignment; data handling sign-off | | | ✅ | |
| Data Engineering | Audit log schema; data warehouse integration | ✅ | | | |
| Support Agents (Pilot) | End users; feedback providers during 2-week pilot | | | ✅ | |
| IT Security | Environment access; network policy for API calls | | | ✅ | |

---

## 7. Scope: MVP, Stretch & Non-Goals

### 7.1 MVP Scope (v1.0 — 90-day build)

The minimum viable product delivers the core AI-assist loop:

| # | Feature | Rationale |
|---|---|---|
| 1 | AI suggestion panel in support console | Core value: AI draft appears alongside ticket |
| 2 | Human approve / reject / edit loop | Safety prerequisite: no AI response sends without agent action |
| 3 | Confidence score display (High / Medium / Low) | Trust calibration: agent knows when to scrutinise more carefully |
| 4 | Source citation (policy document title + page) | Trust & compliance: every suggestion is traceable |
| 5 | PII redaction before LLM call (Presidio) | Privacy: customer PII never enters the LLM API |
| 6 | Fallback to manual queue if confidence < 0.7 | Safety net: low-confidence cases escalated, not shown as AI suggestions |
| 7 | Audit log: every AI suggestion, agent action, outcome | Compliance and improvement loop |
| 8 | Team Lead dashboard: AI-assist rate, override rate, CSAT | Adoption monitoring and decision support |

### 7.2 Stretch Scope (v1.1 — post-pilot, subject to results)

| # | Feature | Trigger Condition |
|---|---|---|
| 1 | Agent feedback loop: tag rejection reason (wrong clause / poor tone / hallucination) | Override rate stabilises; enables model improvement signals |
| 2 | Email digest for Team Lead (daily AI quality summary) | Pilot feedback indicates daily pull vs push preference |
| 3 | Confidence threshold tuning UI for Team Lead | Override rate data available to calibrate threshold |

### 7.3 Out of Scope (v1)

See Section 3.3. Any scope addition to the MVP list requires a formal scope change with VP Customer Success approval.

---

## 8. Functional Requirements

### FR-01: AI Suggestion Panel

| Attribute | Specification |
|---|---|
| **Trigger** | Ticket is opened or assigned to an agent in the support console |
| **Behaviour** | Within the latency budget (P95 ≤ 1.8 s), the panel loads with: (1) AI-generated draft response, (2) confidence indicator, (3) source citation |
| **States** | Loading → Suggestion ready → Approved / Rejected / Edited → Sent |
| **Empty state** | If confidence < 0.7: panel shows "Confidence too low for AI suggestion — manual response required" |
| **Error state** | If LLM API timeout > 2.0 s: panel shows "AI suggestion unavailable — manual response required" with pre-filled search prompt |

### FR-02: Human Approval Gate

| Attribute | Specification |
|---|---|
| **Options** | Approve (send as-is) · Edit then send · Reject (discard suggestion) |
| **Constraint** | No ticket response can be sent without one of the three actions being taken |
| **UI** | Three clearly labelled buttons; Reject triggers optional "reason" dropdown |
| **Logging** | Every action (approve / edit / reject) + timestamp + agent ID logged to audit table |

### FR-03: Confidence Score Display

| Attribute | Specification |
|---|---|
| **Levels** | High (≥ 0.85) · Medium (0.70–0.84) · Low (< 0.70) |
| **Display** | Colour-coded badge: green / amber / (not shown — fallback triggered below 0.70) |
| **Derivation** | Computed from LLM output log-probability distribution (implementation detail for engineering) |
| **PM note** | The specific scoring algorithm is an engineering implementation decision; the PM specifies the tier thresholds and display logic, not the internal calculation method |

### FR-04: Source Citation

| Attribute | Specification |
|---|---|
| **Required fields** | Policy document title · Section or page number · Last updated date of source document |
| **Behaviour** | "Verify source" link opens the source document at the cited section |
| **Fallback** | If no source can be cited with confidence ≥ 0.70, suggestion is not shown (see FR-01 empty state) |

### FR-05: Fallback & Escalation

| Attribute | Specification |
|---|---|
| **Trigger** | Confidence score < 0.70 OR LLM API latency > 2.0 s |
| **Behaviour** | Ticket moves to "Manual Review Required" queue; agent receives pre-populated keyword search to assist manual lookup |
| **Alert** | Team Lead receives dashboard alert if fallback rate exceeds 20 % over a 24-hour period |

### FR-06: Audit Log

| Attribute | Specification |
|---|---|
| **Events logged** | AI suggestion generated · Confidence score · Source cited · Agent action (approve/edit/reject) · Edit diff (if edited) · Final response sent · Timestamp · Agent ID · Ticket ID |
| **Retention** | 7 years (insurance regulatory standard — confirm with Legal) |
| **Access** | Team Lead and Legal / Compliance roles only |
| **Format** | Structured JSON → Data warehouse (Postgres or equivalent) |

### FR-07: Team Lead Analytics Dashboard

| Attribute | Specification |
|---|---|
| **Metrics** | AI-assist rate · Override rate · Average confidence score · CSAT by ticket type · Fallback rate · Cost per resolution (token spend) |
| **Granularity** | Per agent · Per ticket category · Daily / weekly / monthly |
| **Refresh rate** | Daily batch (< 1-hour lag acceptable for v1) |
| **Access** | Team Lead and VP Customer Success |

---

## 9. Non-Functional Requirements

| ID | Category | Requirement | Rationale |
|---|---|---|---|
| NFR-01 | Latency | P95 end-to-end response time ≤ 1.8 s from ticket open to suggestion displayed | Agent workflow cannot be slowed; > 2 s creates abandonment pressure |
| NFR-02 | Latency | Absolute maximum: 2.0 s — if exceeded, trigger fallback (FR-05) | Hard ceiling to protect agent experience |
| NFR-03 | Token budget | ≤ 1,200 tokens per query (input + output combined) | Cost control: keeps cost per resolution ≤ $0.08 at GPT-4o mini pricing |
| NFR-04 | Availability | 99.5 % uptime during business hours (8 AM – 8 PM local) | Support operations require reliability; 99.9 % reserved for future phases |
| NFR-05 | Privacy | PII redacted from all LLM API requests before submission | Customer PII must not enter OpenAI's infrastructure |
| NFR-06 | Data handling | ISO 27001–aligned data handling practices for all stored ticket and log data | Insurance firm compliance requirement |
| NFR-07 | Scalability | System must handle peak load of 500 concurrent agent sessions without latency degradation | Based on firm's concurrent user estimate during peak hours |
| NFR-08 | Auditability | Every LLM call and agent action is logged with tamper-evident timestamps | Regulatory and compliance requirement |
| NFR-09 | Fallback | System degrades gracefully: if AI component is unavailable, support console continues to function normally (AI panel hidden, manual workflow unchanged) | Support operations cannot be blocked by AI component failure |

---

## 10. AI/LLM Specific Requirements

### 10.1 Model Selection

| Attribute | Decision | Rationale |
|---|---|---|
| **Model** | GPT-4o mini | 70 % cost reduction vs GPT-4o with < 5 % quality drop on structured policy retrieval tasks — acceptable for MVP |
| **Provider** | OpenAI API | Existing enterprise relationship assumed; evaluate Azure OpenAI for data residency if required by Legal |
| **Context window** | 128k tokens available; use ≤ 1,200 tokens per query | Constraint is cost management, not context window limit |
| **v2 consideration** | Fine-tune on proprietary policy corpus or evaluate Anthropic Claude if OpenAI data handling terms are unacceptable |

### 10.2 Prompt Design Requirements

| Attribute | Specification |
|---|---|
| **System prompt** | Defines model persona: "You are an insurance policy assistant. Answer only from the provided policy excerpts. If the answer is not in the excerpts, say so." |
| **Policy injection** | Top 3 most relevant policy chunks (retrieved via keyword + semantic search) injected into context |
| **Ticket context** | Redacted ticket text (post-PII removal) injected as user query |
| **Output format** | Structured JSON: `{ "draft_response": "...", "confidence": 0.82, "source": {"title": "...", "page": 14} }` |
| **Guardrails** | Model instructed: do not speculate beyond provided excerpts; cite sources explicitly; flag uncertainty |

### 10.3 Non-Determinism Management

> AI outputs are probabilistic — the same input may produce different outputs across calls. PRDs for AI products must design for this explicitly.

| Non-Determinism Risk | Mitigation |
|---|---|
| Same ticket, different drafts on retry | Acceptable in v1 — agent reviews every draft; consistency is v2 concern |
| Confidence score variance | Use temperature = 0 for consistency; still non-deterministic across API versions |
| Model update by provider changes output quality | Log model version with every call; alert PM if output distribution shifts materially |
| Hallucination (confident but wrong) | Source citation required; "Verify source" always visible; agent education on hallucination risk |

### 10.4 LLM Evaluation Requirements

| Dimension | Method | Target |
|---|---|---|
| Groundedness | Manual spot-check: 20 randomly sampled drafts/week — does the draft match the cited source? | ≥ 90 % of drafts correctly grounded |
| Confidence calibration | Compare confidence score tier to agent override rate by tier — are High confidence suggestions actually overridden less? | High: override rate ≤ 10 %; Medium: ≤ 20 % |
| Factual accuracy | Agent rejection reason tagging (hallucination vs wrong tone vs other) | Hallucination-reason rejections < 5 % of total suggestions |
| Coverage | Fallback rate — what % of tickets get no AI suggestion? | Fallback rate ≤ 15 % |

---

## 11. Feature Backlog & RICE Prioritisation

### RICE Formula
`RICE Score = (Reach × Impact × Confidence) / Effort`
- **Reach:** Number of agents affected per month (max 10 for 100 % of agents)
- **Impact:** 1 = minimal, 2 = low, 3 = medium, 4 = high, 5 = massive
- **Confidence:** 0.5 = low, 0.7 = medium, 0.9 = high, 1.0 = certain
- **Effort:** Estimated person-weeks (1 = 1 week)

### Full Feature Backlog (12 Items)

| # | Feature | Reach | Impact | Confidence | Effort | RICE Score | Priority |
|---|---|---|---|---|---|---|---|
| 1 | Human approval gate | 10 | 3 | 1.0 | 1 | **30.0** | P0 — MVP |
| 2 | PII redaction middleware | 10 | 3 | 0.9 | 1.5 | **20.0** | P0 — MVP |
| 3 | AI suggestion panel | 10 | 3 | 0.9 | 2 | **13.5** | P0 — MVP |
| 4 | Confidence score display | 10 | 3 | 0.9 | 1 | **27.0** | P0 — MVP |
| 5 | Source citation display | 10 | 3 | 0.9 | 1 | **27.0** | P0 — MVP |
| 6 | Audit log | 10 | 3 | 1.0 | 2 | **15.0** | P0 — MVP |
| 7 | Fallback to manual queue | 10 | 3 | 0.9 | 1 | **27.0** | P0 — MVP |
| 8 | Team Lead dashboard | 7 | 3 | 0.8 | 3 | **5.6** | P1 — MVP |
| 9 | Rejection reason tagging | 10 | 2 | 0.8 | 1 | **16.0** | P1 — Stretch |
| 10 | Confidence threshold tuning UI | 4 | 3 | 0.7 | 2 | **4.2** | P2 — Stretch |
| 11 | Email digest for Team Lead | 4 | 2 | 0.7 | 1 | **5.6** | P2 — Stretch |
| 12 | Auto-close (no human review) | 10 | 5 | 0.3 | 4 | **3.75** | P3 — Deferred |

### Prioritisation Decision Notes

**Why Human Approval Gate is RICE #1 (not AI Suggestion Panel):**
The approval gate scores highest because it has the lowest effort (1 week) and 100 % confidence — it is a pure gating mechanism with no ML uncertainty. Without it, the product cannot ship. It is the safety prerequisite for every other feature.

**Why Auto-Close scores lowest (3.75) despite highest Impact (5):**
Confidence score of 0.3 reflects genuine uncertainty about whether the model is accurate enough to auto-close without human review. The business risk of a wrong auto-closed policy response is high (regulatory, reputational). This score should be re-evaluated after 90 days of pilot data shows confidence calibration accuracy.

**Why Multilingual is not on this backlog:**
Multilingual capability is a separate product workstream requiring a different evaluation framework, different embedding models, and a separate Legal/Compliance review. It is a future initiative, not a backlog item.

---

## 12. System Architecture

### 12.1 Architecture Diagram (Text Representation)

```
┌─────────────────────────────────────────────────────────────────┐
│                     AGENT CONSOLE (Browser)                     │
│  ┌──────────────────┐    ┌──────────────────────────────────┐  │
│  │   Ticket View    │    │      AI Suggestion Panel          │  │
│  │  (existing UI)   │    │  ┌────────────────────────────┐  │  │
│  │                  │    │  │ [Draft Response Text]       │  │  │
│  │  Ticket #12345   │    │  │                            │  │  │
│  │  Category: Claim │    │  │ 🟢 High Confidence (0.87)  │  │  │
│  │  Text: [...]     │    │  │ Source: Policy_v3.pdf p.14 │  │  │
│  │                  │    │  │ [Verify Source ↗]          │  │  │
│  └──────────────────┘    │  └────────────────────────────┘  │  │
│                           │  [✅ Approve] [✏️ Edit] [❌ Reject] │  │
│                           └──────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │ HTTPS API call
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        API GATEWAY                              │
│              (Auth · Rate Limiting · Logging)                   │
└──────────────────────┬──────────────────────────────────────────┘
                       │
          ┌────────────┴────────────┐
          │                         │
          ▼                         ▼
┌──────────────────┐    ┌────────────────────────┐
│  PII REDACTION   │    │   POLICY RETRIEVAL     │
│  SERVICE         │    │   SERVICE              │
│  (Presidio)      │    │   (Keyword + Semantic  │
│                  │    │    search over policy  │
│  Removes: Names  │    │    document index)     │
│  Emails, Phone,  │    │                        │
│  Policy numbers  │    │  Returns: Top 3 chunks │
│                  │    │  + source metadata     │
└────────┬─────────┘    └───────────┬────────────┘
         │                          │
         └──────────┬───────────────┘
                    │ Redacted ticket + policy chunks
                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                   PROMPT CONSTRUCTOR                            │
│  System prompt + policy chunks + redacted ticket text          │
│  Total tokens ≤ 1,200                                          │
└──────────────────────────┬──────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                   OPENAI GPT-4o mini                            │
│                   Temperature = 0                               │
│                   Max output tokens = 300                       │
│  Returns: JSON { draft, confidence, source }                    │
└──────────────────────────┬──────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                   RESPONSE HANDLER                              │
│  Validates JSON · Checks confidence threshold                   │
│  Routes: ≥ 0.70 → show suggestion · < 0.70 → fallback         │
└──────────┬────────────────────────────────────────────────────┘
           │                        │
           ▼ (show)                 ▼ (fallback)
  Agent Suggestion Panel    Manual Queue + Pre-filled search
           │
           │ Agent action (approve/edit/reject)
           ▼
┌──────────────────────────────────┐
│          AUDIT LOG               │
│  ticket_id · agent_id · action   │
│  draft · confidence · source     │
│  edit_diff · timestamp           │
│  → Postgres / Data Warehouse     │
└──────────────────────────────────┘
```

### 12.2 Technology Stack

| Component | Technology | Rationale |
|---|---|---|
| Agent console UI | React (embedded panel in existing console) | Minimal disruption; no new tool for agents |
| API gateway | FastAPI (Python) or existing enterprise gateway | Lightweight; Python ecosystem aligns with PII + LLM libraries |
| PII redaction | Microsoft Presidio (open-source) | Mature, production-tested; supports insurance PII entity types |
| Policy search | Keyword (BM25) + Semantic (OpenAI embeddings) | Hybrid search handles exact term queries and semantic intent |
| LLM | OpenAI GPT-4o mini | Cost-performance balance for structured policy retrieval |
| Audit log store | PostgreSQL | Structured, queryable, tamper-evident with append-only table design |
| Dashboard | Internal BI tool (Metabase / existing enterprise BI) | No new tool licence required |

---

## 13. Data Strategy & Privacy

### 13.1 Data Flow

```
Customer ticket (raw)
  → PII redaction (Presidio strips: names, emails, phone numbers, policy numbers, addresses)
  → Redacted ticket text sent to OpenAI API
  → OpenAI response returned
  → Original ticket (with PII) stored only in existing support system (never sent externally)
  → AI suggestion + metadata stored in audit log (no raw PII in audit log)
```

### 13.2 PII Entities to Redact

| Entity Type | Example | Presidio Recogniser |
|---|---|---|
| Person name | "John Smith" | NLP-based |
| Email address | john@example.com | Regex |
| Phone number | +91-99999-99999 | Regex |
| Policy number | POL-2024-00123 | Custom regex (insurance format) |
| Postal address | "12 Main Street, Mumbai" | NLP-based |
| Account number | ACC-456789 | Custom regex |

> **Custom recogniser required for policy number and account number formats** — engineering must implement firm-specific regex patterns. See Dependency D-05.

### 13.3 Data Retention

| Data | Retention Period | Rationale |
|---|---|---|
| Raw ticket (in support system) | Per existing support system policy | Not owned by this product |
| AI suggestion + agent action (audit log) | 7 years | Insurance regulatory standard (verify with Legal) |
| PII-redacted ticket text (if logged) | 90 days | Operational debugging only; purge thereafter |
| Model call logs (token counts, latency) | 1 year | Cost monitoring and performance analysis |

### 13.4 Data Residency

> **Open question (Q-03):** Does the firm require data to remain within India / EU? If yes, evaluate Azure OpenAI (India region) instead of OpenAI API. This is a blocker if data residency is mandated — requires Legal sign-off before API selection is finalised.

---

## 14. Security & Compliance

### 14.1 Security Requirements

| Control | Specification |
|---|---|
| Authentication | Agent SSO via existing identity provider (SAML or OAuth 2.0); no new credentials |
| Authorisation | Role-based: Agent (view suggestions, take actions) · Team Lead (dashboard) · Legal (audit log read-only) |
| Transport encryption | TLS 1.3 minimum for all API calls |
| API key management | OpenAI API key stored in secrets manager (AWS Secrets Manager / HashiCorp Vault); never hardcoded |
| Audit log integrity | Append-only table design; delete operations require two-party authorisation + audit event |

### 14.2 Compliance Alignment

| Framework | Requirement | Implementation |
|---|---|---|
| ISO 27001 | Information security management | PII redaction; access controls; audit logging; encryption at rest and in transit |
| DPDP Act 2023 (India) | Personal data handling | PII redaction before external API; data retention limits; consent tracking (via existing support system) |
| Insurance regulatory | Policy advice liability | Mandatory human approval gate; audit trail of which policy version informed each response |

> **Note:** Specific regulatory requirements should be confirmed with Legal / Compliance. These are assumed based on insurance industry standard and Indian data protection law as of 2026.

---

## 15. Success Metrics & KPIs

### 15.1 Primary KPIs

| Metric | Formula | Baseline (pre-launch) | MVP Target | Measurement Window |
|---|---|---|---|---|
| Mean First-Response Time | Avg time from ticket assigned to first agent response sent | Measure 30 days pre-launch | ≥ 40 % reduction | 90 days post-launch |
| CSAT on AI-assisted tickets | Avg CSAT score on tickets where AI suggestion was shown | Measure 30 days pre-launch | ≥ 4.3 / 5.0 | 90 days post-launch |
| AI Assist Rate | AI-drafted tickets (approved or edited) / total tickets | 0 % (pre-launch) | ≥ 60 % | 90 days post-launch |
| Override Rate | Agent edits + rejects / AI suggestions shown | 0 % (pre-launch) | ≤ 25 % | 90 days post-launch |
| Cost per Resolution | Token spend (USD) / resolved tickets | — | ≤ $0.08 | 90 days post-launch |

### 15.2 Guardrail KPIs (Do Not Cross)

| Guardrail | Threshold | Action if Breached |
|---|---|---|
| PII leakage incidents | 0 | Immediate shutdown of AI component; root cause analysis before restart |
| Hallucination rejection rate | > 5 % of suggestions tagged "hallucination" | Pause AI suggestions; review prompt and retrieval; PM sign-off to restart |
| CSAT drop vs baseline | > 0.3 point drop on AI-assisted tickets | Activate human review for all AI suggestions (override gate tightened) |
| Fallback rate | > 25 % over 7-day rolling average | Tune confidence threshold or expand policy retrieval coverage |

### 15.3 Leading Indicators (Weekly)

| Indicator | Why It Matters |
|---|---|
| Override rate by ticket category | Identifies which ticket types the AI performs poorly on — drives retrieval improvement |
| Average confidence score by day | Trend of scores reveals model degradation or distribution shift |
| Latency P95 by hour | Identifies time-of-day load patterns |
| Pilot agent satisfaction (weekly pulse survey) | Leading indicator of adoption; prevents late surprise churn |

---

## 16. Acceptance Criteria

### AC-01: MVP Launch Readiness (Gate for Pilot)

The product is ready for a 2-week pilot with 10 agents when **all** of the following are true:

- [ ] AI suggestion panel loads within P95 ≤ 1.8 s on 100 test tickets
- [ ] Human approval gate cannot be bypassed — no ticket response can be sent without an Approve / Edit / Reject action
- [ ] PII redaction removes all test PII entities from 20 synthetic test tickets before LLM call (manual verification)
- [ ] Source citation is present and correctly linked on ≥ 90 % of suggestions in test run
- [ ] Fallback state displays correctly when confidence < 0.70 (tested with low-confidence prompts)
- [ ] Audit log captures all required fields for 20 test interactions (manual review)
- [ ] Zero security vulnerabilities rated Critical or High in pre-launch security review
- [ ] Legal / Compliance sign-off on data handling document

### AC-02: Pilot Success (Gate for Full Rollout)

After the 2-week pilot with 10 agents, full rollout is approved when:

- [ ] ≥ 80 % of AI drafts rated "useful" or "very useful" by agents in pilot survey
- [ ] Zero PII leakage incidents during pilot
- [ ] Override rate ≤ 25 % (meaning agents are approving or only lightly editing ≥ 75 % of suggestions)
- [ ] No CSAT degradation vs pre-pilot baseline (≤ 0.1 point drop acceptable)
- [ ] Team Lead can access and interpret the dashboard without training (confirmed via 15-minute observation)

---

## 17. Launch & Rollout Plan

### Phase 0: Pre-launch (Weeks 1–4)
- Legal / Compliance review and sign-off
- Security review (penetration test of PII redaction layer)
- Load test: simulate 500 concurrent sessions
- Policy document index built and validated (retrieval quality spot-check: 50 test queries)
- Agent training: 30-minute session on what the AI can and cannot do, how to reject, how to tag failure reasons

### Phase 1: Pilot (Weeks 5–6)
- 10 agents (volunteer, early-adopter selection)
- Daily check-in with Team Lead
- Weekly pulse survey to agents (5 questions, 2 minutes)
- PM monitors dashboard daily; ready to disable AI component if guardrail KPI breached

### Phase 2: Department Rollout (Weeks 7–12, subject to pilot success)
- All Tier 2 agents (assume ~50)
- Monthly CSAT review
- Confidence threshold tuning based on 6-week data
- Rejection reason tagging feature activated (Stretch scope, FR-09)

### Phase 3: Expansion (Month 4+, subject to Phase 2 results)
- Tier 1 agents (higher volume, different ticket types — requires separate evaluation)
- Additional policy document types
- Multilingual exploration (separate initiative)

---

## 18. Risks & Mitigations

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|
| R-01 | PII leakage through Presidio gaps (custom entity types not configured) | Medium | Critical | Pre-launch: test 100 synthetic tickets with known PII; fail = do not launch | AI/ML Engineer |
| R-02 | Agent automation bias (rubber-stamping AI without reading) | High | High | Override rate monitoring; random spot-check by Team Lead; training on AI limitations | PM + Team Lead |
| R-03 | OpenAI API outage causing support console disruption | Medium | High | Graceful degradation: AI panel hides, manual workflow unchanged (NFR-09) | AI/ML Engineer |
| R-04 | Policy document index staleness (new policy published but not indexed) | Medium | High | Weekly re-indexing job; alert if document is > 30 days old when cited | Data Engineering |
| R-05 | Model update by OpenAI changes output quality silently | Low | High | Log model version per call; weekly confidence score trend monitoring | PM |
| R-06 | Low agent adoption (< 40 % AI-assist rate after 4 weeks) | Medium | Medium | Root cause via pulse survey; retrain on specific ticket categories; consider UI changes | PM |
| R-07 | Token budget exceeded causing cost overrun | Low | Medium | Hard token limit enforced at API call level (not prompt-level); alert if average cost/ticket > $0.06 | AI/ML Engineer |
| R-08 | Data residency violation (ticket data sent to non-compliant region) | Low | Critical | Legal sign-off on OpenAI API data handling terms before launch; evaluate Azure OpenAI if needed | PM + Legal |

---

## 19. Open Questions & Assumptions

| # | Question / Assumption | Type | Owner | Resolution Date |
|---|---|---|---|---|
| Q-01 | Assumption: 48-hour average response time is accurate baseline | Assumption | PM | Measure 30 days pre-launch |
| Q-02 | Assumption: 40 % of agent time spent on internal search | Assumption | PM | Validate in pilot survey Week 1 |
| Q-03 | Does the firm require India data residency? OpenAI API may not satisfy this | Open question | Legal | Required before API selection confirmed |
| Q-04 | What is the existing support console tech stack? React integration assumed | Open question | Frontend Engineer | Confirm before architecture finalised |
| Q-05 | Is 7-year audit log retention the correct legal requirement? | Open question | Legal / Compliance | Required before audit log schema finalised |
| Q-06 | Does "approval gate" require a manager override for high-priority tickets? | Open question | VP Customer Success | Required before FR-02 finalised |
| Q-07 | What is the existing policy document storage format? PDF assumed | Assumption | Data Engineering | Confirm before retrieval service built |

---

## 20. Appendix

### A. Glossary

| Term | Definition |
|---|---|
| AI Assist Rate | % of tickets where the agent used the AI suggestion (approved or edited) as the basis for their response |
| Confidence Score | Machine-estimated probability that the AI suggestion is accurate and grounded; derived from LLM output log-probability |
| CSAT | Customer Satisfaction Score; typically collected via post-resolution survey on a 1–5 scale |
| HITL | Human-in-the-Loop; a design pattern where human review and approval is required before AI output is acted upon |
| Override Rate | % of AI suggestions that the agent edited or rejected rather than approved as-is |
| PII | Personally Identifiable Information; any data that can identify a specific individual |
| Presidio | Microsoft open-source PII detection and anonymisation library |
| RICE | Prioritisation framework: Reach × Impact × Confidence / Effort |
| Token | Unit of text processed by an LLM API; approximately 0.75 words in English |

### B. Revision History

| Version | Date | Author | Changes |
|---|---|---|---|
| 0.1 | Dec 2026 | Aditya Kumar | Initial draft |
| 1.0 | Dec 2026 | Aditya Kumar | First complete version; Legal review pending |

### C. Related Documents

| Document | Location | Status |
|---|---|---|
| Feature_Backlog_RICE.xlsx | `Feature_Backlog_RICE.xlsx` (repository root) | Complete |
| Architecture_Diagram.svg | `docs/Architecture_Diagram.svg` | Complete |
| README.md | `README.md` (repository root) | Complete |
| Dependency_Fix_Guide.md | `docs/Dependency_Fix_Guide.md` | Complete |
