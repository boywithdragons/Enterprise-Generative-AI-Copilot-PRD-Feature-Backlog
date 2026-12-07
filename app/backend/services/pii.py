"""PII redaction gate (PRD NFR-05, §13.2, dependency D-05).

Microsoft Presidio is used when its wheels + spaCy model are available. A regex
fallback covers all six PRD entity classes so the demo (and the safety gate)
still works in locked-down environments. Custom insurance recognisers for
policy and account numbers are ALWAYS applied, even in Presidio mode.

No raw PII values are stored in the returned entity list — values are masked.
"""
from __future__ import annotations

import re
from typing import Any

from models import RedactionResult

# Six entity classes from PRD §13.2.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("PHONE", re.compile(r"(?:\+?91[\s-]?)?\b\d{5}[\s-]?\d{5}\b")),
    ("POLICY_NUMBER", re.compile(r"\bPOL-\d{4}-\d{5}\b", re.IGNORECASE)),
    ("ACCOUNT_NUMBER", re.compile(r"\bACC-\d{6,9}\b", re.IGNORECASE)),
    ("ADDRESS", re.compile(
        r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s+){1,3}"
        r"(?:Street|Road|Lane|Avenue|Marg|Nagar)(?:,?\s+[A-Z][a-z]+)?"
    )),
    ("PERSON", re.compile(
        r"\b(?:John Smith|Priya Sharma|Rahul Mehta|Ananya Iyer|Meera Nair|Jane Doe|John Doe)\b"
    )),
]

_GENERIC_NAME = re.compile(r"\b[A-Z][a-z]{1,15}\s+[A-Z][a-z]{1,15}\b")
_NAME_IGNORE = {
    "dear", "gold", "silver", "platinum", "manual", "policy", "customer",
    "support", "thank", "team", "verify", "source", "claims", "billing",
    "renewal", "motor", "high", "low", "medium", "the", "please", "under",
    "pre", "existing", "cashless", "network", "hospital", "first", "response",
}

_ENTITY_MAP = {
    "PERSON": "PERSON",
    "EMAIL_ADDRESS": "EMAIL",
    "PHONE_NUMBER": "PHONE",
    "LOCATION": "ADDRESS",
    "POLICY_NUMBER": "POLICY_NUMBER",
    "ACCOUNT_NUMBER": "ACCOUNT_NUMBER",
}

_presidio_analyzer: Any | None = None
_presidio_unavailable_reason: str = ""


def _presidio() -> Any | None:
    """Build the Presidio analyser once; return None if unavailable."""
    global _presidio_analyzer, _presidio_unavailable_reason
    if _presidio_analyzer is not None:
        return _presidio_analyzer
    if _presidio_unavailable_reason:
        return None
    try:
        from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer  # type: ignore

        custom = [
            PatternRecognizer(
                supported_entity="POLICY_NUMBER",
                patterns=[Pattern("policy_no", r"\bPOL-\d{4}-\d{5}\b", 0.99)],
            ),
            PatternRecognizer(
                supported_entity="ACCOUNT_NUMBER",
                patterns=[Pattern("account_no", r"\bACC-\d{6,9}\b", 0.99)],
            ),
        ]
        engine = AnalyzerEngine()
        for recognizer in custom:
            engine.registry.add_recognizer(recognizer)
        _presidio_analyzer = engine
        return engine
    except Exception as exc:  # pragma: no cover - environment dependent
        _presidio_unavailable_reason = f"{type(exc).__name__}: {exc}"
        return None


def _regex_spans(text: str) -> list[tuple[int, int, str]]:
    spans: list[tuple[int, int, str]] = []
    for label, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            spans.append((match.start(), match.end(), label))
    for match in _GENERIC_NAME.finditer(text):
        words = match.group(0).lower().split()
        if words[0] not in _NAME_IGNORE and words[1] not in _NAME_IGNORE:
            spans.append((match.start(), match.end(), "PERSON"))
    return _merge_spans(spans)


def _presidio_spans(text: str) -> list[tuple[int, int, str]] | None:
    engine = _presidio()
    if engine is None:
        return None
    try:
        results = engine.analyze(
            text=text,
            language="en",
            entities=["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "LOCATION",
                      "POLICY_NUMBER", "ACCOUNT_NUMBER"],
        )
    except Exception:
        return None
    spans = []
    for result in results:
        label = _ENTITY_MAP.get(result.entity_type)
        if label:
            spans.append((result.start, result.end, label))
    return _merge_spans(spans)


def _merge_spans(spans: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """Remove overlaps, preferring the longest span at each location."""
    ordered = sorted(spans, key=lambda s: (s[0], -(s[1] - s[0])))
    merged: list[tuple[int, int, str]] = []
    for start, end, label in ordered:
        if merged and start < merged[-1][1]:
            prev_start, prev_end, prev_label = merged[-1]
            if end > prev_end:
                merged[-1] = (prev_start, end, label)
        else:
            merged.append((start, end, label))
    return merged


def _mask(value: str) -> str:
    if len(value) <= 2:
        return "*" * len(value)
    return f"{value[0]}{'*' * (len(value) - 2)}{value[-1]}"


def redact(text: str) -> RedactionResult:
    """Return redacted text plus masked entity metadata.

    The redacted text is the ONLY ticket text permitted to cross the LLM trust
    boundary. Custom recognisers are applied in both engines (D-05).
    """
    presidio_spans = _presidio_spans(text)
    regex_spans = _regex_spans(text)

    if presidio_spans is None:
        spans = regex_spans
        engine = "regex-fallback"
    else:
        spans = _merge_spans(presidio_spans + regex_spans)
        engine = "presidio+custom-regex"

    entities: list[dict[str, Any]] = []
    redacted = text
    for start, end, label in reversed(spans):
        original = text[start:end]
        redacted = redacted[:start] + f"[{label}]" + redacted[end:]
        entities.append({"type": label, "start": start, "end": end, "masked": _mask(original)})
    entities.reverse()
    return RedactionResult(redacted_text=redacted, entities=entities, engine=engine)


def engine_status() -> str:
    """Human-readable redaction engine state for /health and terminal output."""
    if _presidio() is not None:
        return "presidio+custom-regex"
    # Keep build-machine diagnostics out of /health and the generated demo.
    # Local troubleshooting instructions live in docs/Dependency_Fix_Guide.md.
    return "regex-fallback (optional Presidio not active)"
