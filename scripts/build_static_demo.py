#!/usr/bin/env python3
"""Build the GitHub Pages demo (index.html) from the real Python pipeline.

The generated page is fully self-contained: on GitHub Pages or file:// it uses
embedded deterministic data through an in-page mock API; when opened from the
local Python server it calls the real /api/* endpoints instead.

    python scripts/build_static_demo.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BACKEND = os.path.join(ROOT, "app", "backend")
SOURCE_UI = os.path.join(ROOT, "app", "frontend", "standalone.html")
OUTPUT = os.path.join(ROOT, "index.html")

# Build against an isolated database so the repository audit log is untouched.
_TEMP_DB = os.path.join(tempfile.gettempdir(), "copilot_static_demo_build.db")
if os.path.exists(_TEMP_DB):
    os.remove(_TEMP_DB)
os.environ["AUDIT_DB_PATH"] = _TEMP_DB
os.environ["USE_MOCK_LLM"] = "true"
sys.path.insert(0, BACKEND)

from services import audit, metrics, pipeline, seed  # noqa: E402

API_FUNCTION = """async function api(path, options) {
  const res = await fetch(path, options);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}"""

STATIC_SHIM = r"""
const DEMO_DATA = __DEMO_DATA__;
const STATIC_MODE = location.protocol === 'file:' ||
  !['localhost', '127.0.0.1', '[::1]'].includes(location.hostname);
const mockState = {
  tickets: DEMO_DATA.tickets.map(t => ({ ...t })),
  audit: DEMO_DATA.audit.map(e => ({ ...e })),
};

function dashboardFromEvents() {
  const ev = mockState.audit;
  const sugg = ev.filter(e => e.event_type === 'suggestion_generated');
  const actions = ev.filter(e => e.event_type === 'agent_action');
  const falls = ev.filter(e => e.event_type === 'fallback_triggered');
  const approved = actions.filter(e => e.action === 'approve').length;
  const edited = actions.filter(e => e.action === 'edit').length;
  const rejected = actions.filter(e => e.action === 'reject').length;
  const shown = sugg.length;
  const byCat = {};
  actions.forEach(e => {
    const c = e.category || 'Uncategorised';
    byCat[c] = byCat[c] || { n: 0, o: 0 };
    byCat[c].n++;
    if (e.action === 'edit' || e.action === 'reject') byCat[c].o++;
  });
  const override_by_category = {};
  Object.keys(byCat).forEach(c => {
    override_by_category[c] = +(byCat[c].o / byCat[c].n).toFixed(3);
  });
  const avg = values => values.length
    ? +(values.reduce((a, b) => a + b, 0) / values.length).toFixed(2) : 0;
  const avg_csat = avg(actions.map(e => e.csat).filter(v => v !== null && v !== undefined));
  const avg_confidence = avg(sugg.map(e => e.confidence).filter(v => v !== null && v !== undefined));
  const fallback_rate = (shown + falls.length)
    ? +(falls.length / (shown + falls.length)).toFixed(4) : 0;
  const hallucination_rate = shown
    ? actions.filter(e => e.rejection_reason === 'hallucination').length / shown : 0;
  return {
    ...DEMO_DATA.dashboard,
    suggestions_shown: shown,
    actions_recorded: actions.length,
    fallback_events: falls.length,
    ai_assist_rate: shown ? +((approved + edited) / shown).toFixed(4) : 0,
    override_rate: shown ? +((edited + rejected) / shown).toFixed(4) : 0,
    approve_rate: shown ? +(approved / shown).toFixed(4) : 0,
    avg_confidence: avg_confidence,
    fallback_rate: fallback_rate,
    avg_csat: avg_csat,
    override_by_category: override_by_category,
    guardrails: [
      { name: 'PII leakage incidents', value: '0', threshold: '0', ok: true },
      { name: 'Hallucination-tagged rejections',
        value: (hallucination_rate * 100).toFixed(1) + '%', threshold: '< 5 %',
        ok: hallucination_rate < 0.05 },
      { name: 'CSAT change vs baseline',
        value: (avg_csat - 4.2 >= 0 ? '+' : '') + (avg_csat - 4.2).toFixed(2),
        threshold: '> -0.3 pt', ok: avg_csat - 4.2 > -0.3 },
      { name: 'Fallback rate (7-day rolling)',
        value: (fallback_rate * 100).toFixed(1) + '%', threshold: '<= 25 %',
        ok: fallback_rate <= 0.25 },
    ],
    recent_events: ev.slice(-12).reverse().map(e => ({
      timestamp: e.timestamp, ticket_id: e.ticket_id, event_type: e.event_type,
      action: e.action, reason: e.rejection_reason, agent_id: e.agent_id,
      confidence: e.confidence,
    })),
  };
}

async function mockApi(path, options) {
  const method = (options && options.method) || 'GET';
  let body = {};
  try { body = options && options.body ? JSON.parse(options.body) : {}; } catch (e) {}
  const p = path.split('?')[0];
  const stamp = () => new Date().toISOString();
  if (p === '/api/health') return DEMO_DATA.health;
  if (p === '/api/tickets' && method === 'GET') {
    return mockState.tickets.map(t => ({ ...t }));
  }
  if (p.indexOf('/api/tickets/') === 0 && method === 'GET') {
    const id = p.split('/').pop();
    const ticket = mockState.tickets.find(t => t.id === id);
    return ticket ? { ...ticket } : { error: 'Ticket not found' };
  }
  if (p === '/api/suggestions' && method === 'POST') {
    return DEMO_DATA.suggestions[body.ticket_id] || {
      ticket_id: String(body.ticket_id || ''), available: false,
      reason: 'unknown_ticket', confidence: 0, keywords: [], tier: 'low',
    };
  }
  if (p === '/api/actions' && method === 'POST') {
    const ticket = mockState.tickets.find(t => t.id === body.ticket_id);
    if (!ticket) return { error: 'Unknown ticket' };
    const final = body.action === 'reject' ? 'DISCARDED' : 'SENT';
    ticket.status = final;
    mockState.audit.push({
      event_id: 'static-' + Date.now(), ticket_id: ticket.id,
      event_type: 'agent_action', action: body.action,
      agent_id: body.agent_id || 'A-17', timestamp: stamp(),
      category: ticket.category, confidence: 0.8, csat: ticket.csat,
      final_response: final, rejection_reason: body.rejection_reason || null,
      response_hours: 27.6, prompt_tokens: 420, completion_tokens: 118,
      model: 'gpt-4o-mini (mock)',
    });
    return {
      ticket_id: ticket.id, action: body.action, status: final,
      event_id: 'static', timestamp: stamp(), audit_logged: true,
    };
  }
  if (p === '/api/dashboard') return dashboardFromEvents();
  if (p === '/api/audit') {
    const query = new URLSearchParams(path.split('?')[1] || '');
    const id = query.get('ticket_id');
    return mockState.audit.filter(e => !id || e.ticket_id === id);
  }
  if (p === '/api/demo/reset') {
    mockState.tickets = DEMO_DATA.tickets.map(t => ({ ...t }));
    mockState.audit = DEMO_DATA.audit.map(e => ({ ...e }));
    return { reset: true, events: mockState.audit.length };
  }
  throw new Error('Unknown endpoint: ' + p);
}

async function api(path, options) {
  if (STATIC_MODE) return mockApi(path, options);
  try {
    const res = await fetch(path, options);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || res.statusText);
    return data;
  } catch (e) {
    // GitHub Pages / file:// / backend down: use the embedded deterministic demo.
    return mockApi(path, options);
  }
}"""


def main() -> int:
    with open(SOURCE_UI, "r", encoding="utf-8") as handle:
        html = handle.read()
    if API_FUNCTION not in html:
        raise SystemExit("Could not locate api() function in standalone.html")

    seed.seed_if_empty()
    tickets = [ticket.to_dict() for ticket in pipeline.list_tickets()]
    suggestions = {
        ticket["id"]: pipeline.generate_suggestion(ticket["id"]).to_dict()
        for ticket in tickets
    }
    payload = {
        "health": pipeline.health(),
        "tickets": tickets,
        "suggestions": suggestions,
        "dashboard": metrics.compute_dashboard(),
        "audit": audit.events(limit=500),
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).replace("<", "\\u003c")
    html = html.replace(API_FUNCTION, STATIC_SHIM.replace("__DEMO_DATA__", encoded))
    html = html.replace(
        "async function init() {\n",
        "async function init() {\n"
        "  if (STATIC_MODE) {\n"
        "    const brand = document.querySelector('.brand span');\n"
        "    if (brand) brand.textContent = '· static demo (no backend)';\n"
        "  }\n",
        1,
    )

    with open(OUTPUT, "w", encoding="utf-8") as handle:
        handle.write(html)
    print(f"Wrote {os.path.relpath(OUTPUT, ROOT)} "
          f"({len(tickets)} tickets, {len(suggestions)} suggestions, "
          f"{len(payload['audit'])} audit events, {len(html):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
