import { useCallback, useEffect, useState } from 'react';
import TicketList from './components/TicketList.jsx';
import TicketView from './components/TicketView.jsx';
import SuggestionPanel from './components/SuggestionPanel.jsx';
import Dashboard from './components/Dashboard.jsx';

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || response.statusText);
  return data;
}

export default function App() {
  const [tab, setTab] = useState('console');
  const [tickets, setTickets] = useState([]);
  const [selected, setSelected] = useState(null);
  const [ticket, setTicket] = useState(null);
  const [suggestion, setSuggestion] = useState(null);
  const [mode, setMode] = useState('connecting…');
  const [toast, setToast] = useState('');

  useEffect(() => {
    api('/api/health')
      .then((h) => setMode(`${h.llm_mode} LLM · threshold ${h.confidence_threshold}`))
      .catch(() => setMode('API offline — start the backend'));
    api('/api/tickets')
      .then((list) => {
        setTickets(list);
        if (list.length) setSelected(list[0].id);
      })
      .catch((e) => setToast(`Could not load tickets: ${e.message}`));
  }, []);

  useEffect(() => {
    if (!selected) return;
    let live = true;
    setSuggestion(null);
    api(`/api/tickets/${encodeURIComponent(selected)}`)
      .then((data) => live && setTicket(data))
      .catch((e) => setToast(e.message));
    api('/api/suggestions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ticket_id: selected }),
    })
      .then((data) => live && setSuggestion(data))
      .catch((e) => live && setToast(`Suggestion failed: ${e.message}`));
    return () => { live = false; };
  }, [selected]);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(''), 3000);
    return () => clearTimeout(timer);
  }, [toast]);

  const submitAction = useCallback(async (payload) => {
    try {
      const result = await api('/api/actions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticket_id: selected, agent_id: 'A-17', ...payload }),
      });
      setTicket((current) => (current ? { ...current, status: result.status } : current));
      setToast(`${payload.action.toUpperCase()} logged to audit · ${result.status}`);
      return true;
    } catch (e) {
      setToast(`Action failed: ${e.message}`);
      return false;
    }
  }, [selected]);

  return (
    <div className="app">
      <header className="top">
        <div className="brand">AI Copilot <span>· P-01 prototype</span></div>
        <nav className="tabs">
          <button className={`tab ${tab === 'console' ? 'active' : ''}`} onClick={() => setTab('console')}>Agent Console</button>
          <button className={`tab ${tab === 'dashboard' ? 'active' : ''}`} onClick={() => setTab('dashboard')}>Team Lead Dashboard</button>
        </nav>
        <div className="status"><i className="dot" />{mode}</div>
      </header>

      <main className="wrap">
        {tab === 'console' ? (
          <div className="console">
            <div className="card">
              <h3>Ticket queue</h3>
              <TicketList tickets={tickets} selected={selected} onSelect={setSelected} />
            </div>
            <div className="card">
              <h3>{ticket ? `Ticket #${ticket.id}` : 'Ticket'}</h3>
              <TicketView ticket={ticket} />
            </div>
            <div className="card">
              <h3>AI suggestion · human approval required</h3>
              <SuggestionPanel suggestion={suggestion} onSubmit={submitAction} />
            </div>
          </div>
        ) : <Dashboard />}
      </main>

      {toast && <div className="toast show">{toast}</div>}
    </div>
  );
}
