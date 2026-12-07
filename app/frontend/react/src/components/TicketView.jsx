export default function TicketView({ ticket }) {
  if (!ticket) return <div className="pad"><span className="spinner" />Opening ticket…</div>;
  return (
    <div className="pad">
      <div className="meta">
        <span>{ticket.category}</span>
        <span>Priority: {ticket.priority}</span>
        <span>Received: {ticket.received_at.slice(0, 16).replace('T', ' ')}</span>
        <span>Status: {ticket.status}</span>
      </div>
      <div className="ticket-text">{ticket.body}</div>
      <div className="notice">
        PII redaction runs before the LLM call. The draft is grounded in retrieved policy
        excerpts; nothing is sent without your approval.
      </div>
    </div>
  );
}
