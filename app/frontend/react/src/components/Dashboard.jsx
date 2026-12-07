import { useEffect, useState } from 'react';

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let live = true;
    fetch('/api/dashboard')
      .then((response) => response.json())
      .then((payload) => live && setData(payload))
      .catch((e) => live && setError(e.message));
    return () => { live = false; };
  }, []);

  if (error) return <div className="card pad">Dashboard unavailable: {error}</div>;
  if (!data) return <div className="card pad"><span className="spinner" />Loading metrics…</div>;

  const cards = [
    ['AI assist rate', `${(data.ai_assist_rate * 100).toFixed(1)}%`, 'target ≥ 60%'],
    ['Override rate', `${(data.override_rate * 100).toFixed(1)}%`, 'target ≤ 25%'],
    ['Avg confidence', data.avg_confidence.toFixed(2), 'High ≥ 0.85'],
    ['Fallback rate', `${(data.fallback_rate * 100).toFixed(1)}%`, 'target ≤ 15%'],
    ['Cost / resolution', `$${data.cost_per_resolution.toFixed(5)}`, 'target ≤ $0.08'],
    ['CSAT', `${data.avg_csat.toFixed(2)} / 5`, 'target ≥ 4.3'],
    ['First-response time', `${data.mean_first_response_hours} h`,
      `−${(data.response_time_reduction * 100).toFixed(1)}% vs assumed 48 h`],
    ['Latency P95', `${data.latency_p95_ms} ms`, 'target ≤ 1800 ms'],
  ];

  return (
    <div>
      <div className="metrics">
        {cards.map(([label, value, note]) => (
          <div className="metric" key={label}>
            <label>{label}</label><strong>{value}</strong><small>{note}</small>
          </div>
        ))}
      </div>
      <div className="two">
        <div className="card">
          <h3>Override rate by category</h3>
          <div className="pad">
            {Object.entries(data.override_by_category || {}).map(([category, rate]) => (
              <div style={{ marginBottom: 11 }} key={category}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span>{category}</span><b>{(rate * 100).toFixed(0)}%</b>
                </div>
                <div className="bar"><i style={{ width: `${Math.min(100, rate * 300)}%` }} /></div>
              </div>
            ))}
          </div>
        </div>
        <div className="card">
          <h3>Guardrails (do not cross)</h3>
          <div className="pad">
            <table>
              <thead><tr><th>Guardrail</th><th>Value</th><th>Threshold</th></tr></thead>
              <tbody>
                {data.guardrails.map((guardrail) => (
                  <tr key={guardrail.name}>
                    <td>{guardrail.name}</td>
                    <td className={guardrail.ok ? 'ok' : 'bad'}>
                      {guardrail.value} {guardrail.ok ? '✓' : '✗'}
                    </td>
                    <td>{guardrail.threshold}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="fine">{data.window}</div>
          </div>
        </div>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3>Recent audit events</h3>
        <div className="pad">
          <table>
            <thead><tr><th>Time</th><th>Ticket</th><th>Event</th><th>Action</th><th>Reason</th><th>Agent</th></tr></thead>
            <tbody>
              {data.recent_events.map((event, index) => (
                <tr key={`${event.timestamp}-${index}`}>
                  <td>{event.timestamp.slice(11, 19)}</td>
                  <td>#{event.ticket_id}</td>
                  <td>{event.event_type}</td>
                  <td>{event.action || '—'}</td>
                  <td>{event.reason || '—'}</td>
                  <td>{event.agent_id || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
