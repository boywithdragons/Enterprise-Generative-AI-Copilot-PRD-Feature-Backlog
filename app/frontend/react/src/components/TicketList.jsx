export default function TicketList({ tickets, selected, onSelect }) {
  if (!tickets.length) {
    return <div className="skeleton"><span className="spinner" />Loading tickets…</div>;
  }
  return (
    <div>
      {tickets.map((ticket) => (
        <div
          key={ticket.id}
          className={`ticket ${ticket.id === selected ? 'active' : ''}`}
          onClick={() => onSelect(ticket.id)}
          role="button"
          tabIndex={0}
          onKeyDown={(event) => event.key === 'Enter' && onSelect(ticket.id)}
        >
          <b>#{ticket.id} · {ticket.subject}</b>
          <small>
            {ticket.category} ·{' '}
            <span className={`pill ${ticket.priority.toLowerCase()}`}>{ticket.priority}</span>
          </small>
        </div>
      ))}
    </div>
  );
}
