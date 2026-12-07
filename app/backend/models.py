"""Plain dataclasses shared by FastAPI and the zero-dependency server.

Keeping these dependency-free means the same domain objects are used in both
entry points. FastAPI request bodies are declared in main.py with Pydantic.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Ticket:
    id: str
    subject: str
    category: str
    priority: str
    received_at: str
    body: str
    csat: float | None = None
    status: str = "Open"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Citation:
    title: str
    section: str
    page: int
    last_updated: str
    doc_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RedactionResult:
    redacted_text: str
    entities: list[dict[str, Any]] = field(default_factory=list)
    engine: str = "regex-fallback"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Chunk:
    doc_id: str
    title: str
    section: str
    page: int
    last_updated: str
    text: str
    score: float = 0.0

    @property
    def citation(self) -> Citation:
        return Citation(self.title, self.section, self.page, self.last_updated, self.doc_id)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LLMResult:
    draft_response: str
    confidence: float
    source: dict[str, Any]
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    engine: str

    @property
    def tier(self) -> str:
        if self.confidence >= 0.85:
            return "high"
        if self.confidence >= 0.70:
            return "medium"
        return "low"

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["tier"] = self.tier
        return data


@dataclass
class Suggestion:
    ticket_id: str
    available: bool
    reason: str = ""
    draft_response: str = ""
    confidence: float = 0.0
    tier: str = "low"
    source: dict[str, Any] | None = None
    keywords: list[str] = field(default_factory=list)
    latency_ms: float = 0.0
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    pii_entities: int = 0
    redaction_engine: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
