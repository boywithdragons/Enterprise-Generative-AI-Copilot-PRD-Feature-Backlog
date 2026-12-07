# Wireframes — Enterprise Customer Support AI Copilot

Derived from PRD-P01-v1.0 §8 (Functional Requirements) and the FR-01 state model:
`Loading → Suggestion ready → Approved / Rejected / Edited → Sent`.
Vector sheet: [`Figma_Wireframes.svg`](Figma_Wireframes.svg). An interactive version of frame 1 is runnable in [`../app/frontend/standalone.html`](../app/frontend/standalone.html).

> **Illustrative values:** dates, confidence scores and quoted clauses in the
> mock frames are layout placeholders. Live values come from
> `app/backend/data/tickets.json`, `policies.json` and the pipeline.

---

## Design system (v1)

| Token | Value | Usage |
|---|---|---|
| Primary navy | `#1F3864` | Headers, primary buttons, links |
| Success green | `#2E7D32` | High confidence, approved state |
| Warning amber | `#B8860B` | Medium confidence, edited state |
| Danger red | `#C0553D` | Reject, fallback, guardrail breach |
| Neutral surface | `#F5F7FA` | Panel backgrounds |
| Border | `#D6DEE8` | Cards and dividers |
| Type | Segoe UI / Inter, 13–15 px body, 18–22 px headings | Existing console familiarity |
| Spacing | 8 px grid; 16 px card padding | Dense agent workflow |
| Accessibility | WCAG 2.1 AA contrast; badge has text + shape, not colour alone | Insurance enterprise procurement |

---

## Frame 1 — Agent console, suggestion ready (FR-01 · FR-03 · FR-04)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Support Console   [Tickets] [AI Assist] [Dashboard]        Alex ▾   🔔 2             │
├───────────────────┬───────────────────────────────┬─────────────────────────────────┤
│ TICKET QUEUE      │ TICKET #1042                  │ AI SUGGESTION          ⓘ HITL    │
│ ┌───────────────┐ │ Category: Claim / Exclusion   │ ┌─────────────────────────────┐ │
│ │#1042  Claim   │ │ Priority: High · SLA 6h      │ │ DRAFT RESPONSE              │ │
│ │  ● High       │ │ Received: 12 Nov 09:14       │ │                             │ │
│ ├───────────────┤ │ ───────────────────────────── │ │ Dear Customer,              │ │
│ │#1043  Billing │ │ Customer: [REDACTED]          │ │ ...the exclusion for pre-   │ │
│ │#1044  Renewal │ │ "Is a pre-existing condition  │ │ existing conditions applies │ │
│ │#1045  Claim   │ │  covered under plan gold?"    │ │ as set out in clause 4.2...  │ │
│ │#1046  Claim   │ │                               │ └─────────────────────────────┘ │
│ └───────────────┘ │ ⚠ PII redacted before AI call │                                 │
│                   │                               │ 🟢 HIGH CONFIDENCE  0.87         │
│  Filter: Claims ▾ │ [Open policy PDF] [Reply]     │ Source: Gold Plan Policy v3     │
│                   │                               │ Section 4.2 · p.14 · upd 02 Nov  │
│                   │                               │ [Verify source ↗]               │
│                   │                               │                                 │
│                   │                               │ [✅ Approve] [✏️ Edit] [❌ Reject] │
│                   │                               │ Time to suggestion: 1.2 s         │
└───────────────────┴───────────────────────────────┴─────────────────────────────────┘
```

**Annotations**
- Badge is green + labelled "HIGH" (colour is not the only signal).
- "Verify source" opens the exact section of the cited document (FR-04).
- All three actions are visible and equally weighted; no default "send" (FR-02).
- PII notice makes the privacy step legible to the agent (NFR-05).

---

## Frame 2 — Low-confidence fallback (FR-01 empty state · FR-05)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ TICKET #1047 · Claim · "Does the grace period apply if I paid on the 32nd?"         │
├──────────────────────────────────────────────────────────────────────────────────────┤
│  AI SUGGESTION                                                                       │
│  ┌──────────────────────────────────────────────────────────────────────────┐       │
│  │  ⚠  Confidence too low for an AI suggestion                             │       │
│  │     Manual response required.                                            │       │
│  │                                                                          │       │
│  │     Score: 0.62  (threshold 0.70)                                        │       │
│  │     Suggested search terms:  grace period  ·  late payment  ·  lapse     │       │
│  │     [Copy search terms]   [Open policy index]                            │       │
│  └──────────────────────────────────────────────────────────────────────────┘       │
│  Ticket moved to: "Manual Review Required" queue                                    │
│  Team Lead alert: fallback rate 21.4% over last 24h  ⚠                              │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

**States to spec in Figma:** `loading (skeleton)` · `ready-high` · `ready-medium` · `fallback-low` · `api-timeout` · `acting` · `acted` · `sent`.

---

## Frame 3 — Reject with reason + audit confirmation (FR-02 · FR-06 · stretch FR-09)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  AI SUGGESTION — REJECT FLOW                                                         │
├──────────────────────────────────────────────────────────────────────────────────────┤
│  [🟢 High 0.86]  Draft: "Under clause 7.1, cashless claims are..."                  │
│  Source: Network Hospital Guide · p.8 · [Verify source ↗]                           │
│                                                                                      │
│  You rejected this suggestion.                                                       │
│  Reason (optional):  [ Wrong clause        ▾ ]                                       │
│                        Wrong clause                                                  │
│                        Poor tone                                                      │
│                        Hallucination                                                  │
│                        Other                                                          │
│  Comment (optional): [____________________________________]                          │
│                                                                                      │
│  [Confirm rejection]   [Undo]                                                         │
│                                                                                      │
│  ┌──────────────────────────────────────────────────────────────────────────┐        │
│  │ ✓ Logged to audit: ticket #1042 · agent A-17 · action=reject             │        │
│  │   reason=wrong_clause · timestamp=2026-12-04T09:22:41Z                   │        │
│  └──────────────────────────────────────────────────────────────────────────┘        │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

**Annotations**
- Edit stores a diff against the original draft, not just the final text (FR-06).
- Rejection reasons feed the hallucination guardrail (< 5 % of suggestions).

---

## Frame 4 — Team Lead dashboard (FR-07 · §15 KPIs)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  AI Copilot — Team Lead Dashboard        Last 30 days ▾   Category: All ▾   Export   │
├──────────────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌───────────┐ │
│  │ AI ASSIST    │ │ OVERRIDE     │ │ AVG CONF.    │ │ FALLBACK     │ │ COST /RES │ │
│  │    64.2%     │ │    18.7%     │ │    0.81      │ │    11.3%     │ │  $0.061   │ │
│  │ target ≥60%  │ │ target ≤25%  │ │ High 0.85+   │ │ target ≤15%  │ │ ≤ $0.08   │ │
│  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘ └───────────┘ │
│                                                                                      │
│  OVERRIDE RATE BY CATEGORY        │  GUARDRAILS                                      │
│  Claim / exclusion  ████████ 28%  │  PII leaks            0   ✓                      │
│  Billing            █████ 17%     │  Hallucination tags   2.1% ✓ (<5%)               │
│  Renewal            ███ 11%       │  CSAT delta          +0.1 ✓                      │
│  Motor claim        ██████ 21%    │  Fallback 7d rolling  11.3% ✓                    │
│                                    │                                                  │
│  FIRST-RESPONSE TIME  ────────╲    │  RECENT AUDIT EVENTS                             │
│  48h baseline → 27.6h (−42.5%)    │  09:22  #1042  reject   wrong_clause  A-17       │
│                                    │  09:18  #1041  approve  —             A-04       │
│  [View by agent]  [View CSAT]      │  09:11  #1040  edit     tone          A-11       │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

**Annotations**
- Daily batch refresh (< 1 h lag acceptable for v1).
- Access restricted to Team Lead and VP Customer Success; audit log read-only for Legal.
- Threshold breach turns the card red and surfaces the exact guardrail action from PRD §15.2.

---

## Figma hand-off checklist

- [ ] Create components: `ConfidenceBadge`, `SourceCitation`, `ActionButton`, `MetricCard`, `GuardrailRow`
- [ ] Define variants for all 8 states listed under Frame 2
- [ ] Add auto-layout for the three-column console (280 px / fluid / 380 px)
- [ ] Prototype links: Approve → sent toast, Edit → inline textarea + Save, Reject → reason dropdown
- [ ] Annotate FR IDs on each frame for engineering traceability
- [ ] Export frames to PDF for the portfolio (`Figma_Wireframes.pdf` — generate from Figma on publish)
