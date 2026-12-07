import { useEffect, useState } from 'react';

export default function SuggestionPanel({ suggestion, onSubmit }) {
  const [mode, setMode] = useState('idle');
  const [editor, setEditor] = useState('');
  const [reason, setReason] = useState('wrong_clause');

  useEffect(() => {
    setMode('idle');
    setEditor('');
    setReason('wrong_clause');
  }, [suggestion]);

  if (!suggestion) {
    return <div className="pad skeleton"><span className="spinner" />Generating grounded draft…</div>;
  }

  const footer = (
    <div className="fine">
      {suggestion.model} · {suggestion.latency_ms} ms · {suggestion.prompt_tokens} in /{' '}
      {suggestion.completion_tokens} out tokens · {suggestion.pii_entities} PII entities removed
      ({suggestion.redaction_engine})
    </div>
  );

  if (!suggestion.available) {
    return (
      <div className="pad">
        <div className="fallback">
          <h4>
            ⚠{' '}
            {suggestion.reason === 'confidence_below_threshold'
              ? 'Confidence too low for an AI suggestion'
              : 'AI suggestion unavailable'}
          </h4>
          <div>
            Manual response required. Confidence {suggestion.confidence.toFixed(2)} (threshold 0.70).
            Ticket moved to the Manual Review queue.
          </div>
          <div className="chips">
            {(suggestion.keywords || []).map((keyword) => (
              <span className="chip" key={keyword}>{keyword}</span>
            ))}
          </div>
          {footer}
        </div>
      </div>
    );
  }

  const cancel = () => setMode('idle');

  return (
    <div className="pad">
      <span className={`badge ${suggestion.tier}`}>
        {suggestion.tier.toUpperCase()} CONFIDENCE · {suggestion.confidence.toFixed(2)}
      </span>
      <div className="draft" style={{ marginTop: 12 }}>{suggestion.draft_response}</div>
      <div className="source">
        <b>Source citation</b><br />
        {suggestion.source?.title} · section {suggestion.source?.section} · page{' '}
        {suggestion.source?.page}<br />
        Last updated: {suggestion.source?.last_updated}
        <br /><a href="#verify" onClick={(event) => event.preventDefault()}>Verify source ↗</a>
      </div>

      {mode === 'idle' && (
        <div className="actions">
          <button className="btn approve" onClick={() => onSubmit({ action: 'approve' })}>✅ Approve</button>
          <button className="btn" onClick={() => { setEditor(suggestion.draft_response); setMode('edit'); }}>
            ✏️ Edit then send
          </button>
          <button className="btn reject" onClick={() => setMode('reject')}>❌ Reject</button>
        </div>
      )}

      {mode === 'edit' && (
        <div className="editor">
          <textarea rows="7" value={editor} onChange={(event) => setEditor(event.target.value)} />
          <div className="row">
            <button
              className="btn approve"
              onClick={async () => {
                const ok = await onSubmit({ action: 'edit', edited_response: editor });
                if (ok) cancel();
              }}
            >
              Save &amp; send
            </button>
            <button className="btn" onClick={cancel}>Cancel</button>
          </div>
        </div>
      )}

      {mode === 'reject' && (
        <div className="editor">
          <select value={reason} onChange={(event) => setReason(event.target.value)}>
            <option value="wrong_clause">Wrong clause</option>
            <option value="poor_tone">Poor tone</option>
            <option value="hallucination">Hallucination</option>
            <option value="other">Other</option>
          </select>
          <div className="row">
            <button
              className="btn reject"
              onClick={async () => {
                const ok = await onSubmit({ action: 'reject', rejection_reason: reason });
                if (ok) cancel();
              }}
            >
              Confirm rejection
            </button>
            <button className="btn" onClick={cancel}>Cancel</button>
          </div>
        </div>
      )}
      {footer}
    </div>
  );
}
