"""Grounded draft generation (PRD §10).

Two execution paths share the same contract:
  * mock  — deterministic, template-based, uses the retrieved excerpt verbatim
  * live  — OpenAI GPT-4o mini, temperature 0, structured JSON, hard token budget

Mock mode is the default. It demonstrates the product contract and safety gates
without claiming anything about model quality or requiring an API key.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass

from config import settings
from models import Chunk, LLMResult

SYSTEM_PROMPT = (
    "You are an insurance policy assistant. Answer only from the provided policy excerpts. "
    "If the answer is not in the excerpts, say so. Do not speculate. "
    "Cite the policy document title, section and page explicitly. "
    "Flag uncertainty rather than inventing a clause. "
    "Return ONLY valid JSON with keys: draft_response (string), confidence (number 0-1), "
    "source (object with title, section, page, last_updated)."
)


class LLMError(RuntimeError):
    """Raised when the LLM call fails or returns an unusable response."""


@dataclass
class Prompt:
    messages: list[dict[str, str]]
    prompt_tokens: int
    included_chunks: list[Chunk]


def _encode(text: str) -> list[int]:
    """tiktoken when installed; deterministic word estimate otherwise."""
    try:  # pragma: no cover - optional dependency
        import tiktoken  # type: ignore

        return tiktoken.encoding_for_model(settings.model).encode(text)
    except Exception:
        return list(range(max(1, int(len(text.split()) * 1.33))))


def estimate_tokens(text: str) -> int:
    return len(_encode(text))


def build_messages(redacted_text: str, chunks: list[Chunk]) -> Prompt:
    """Construct the prompt and enforce the 1,200-token hard cap (NFR-03)."""
    budget = max(200, settings.max_tokens - settings.max_output_tokens)
    included: list[Chunk] = []
    used = len(_encode(SYSTEM_PROMPT)) + 20

    for chunk in chunks:
        block = (
            f"[SOURCE {chunk.doc_id}] {chunk.title} | section {chunk.section} | "
            f"page {chunk.page} | updated {chunk.last_updated}\n{chunk.text}"
        )
        cost = len(_encode(block)) + 8
        if used + cost > budget and included:
            continue
        if used + cost > budget:
            # Single oversized chunk: truncate its text to fit.
            room = max(80, budget - used - 120)
            words = chunk.text.split()
            truncated = " ".join(words[:room])
            chunk = Chunk(chunk.doc_id, chunk.title, chunk.section, chunk.page,
                          chunk.last_updated, truncated, chunk.score)
            block = (
                f"[SOURCE {chunk.doc_id}] {chunk.title} | section {chunk.section} | "
                f"page {chunk.page} | updated {chunk.last_updated}\n{truncated}"
            )
            cost = len(_encode(block)) + 8
        included.append(chunk)
        used += cost

    policy_context = "\n\n".join(
        f"[SOURCE {c.doc_id}] {c.title} | section {c.section} | page {c.page} | "
        f"updated {c.last_updated}\n{c.text}" for c in included
    )
    prefix = (
        "POLICY EXCERPTS:\n" + (policy_context or "No excerpts available.") +
        "\n\nREDACTED CUSTOMER TICKET:\n"
    )
    suffix = (
        "\n\nWrite a concise, professional reply to the customer. "
        "Use only the excerpts above."
    )
    notice = " [...truncated to fit token budget]"

    # Hard NFR-03 cap includes the ticket text, not just the retrieved chunks.
    # Count the whole prompt on each attempt: the word-based estimator is not
    # strictly additive, so a pre-computed remainder can be off by a token.
    def fits(candidate: str) -> bool:
        return (estimate_tokens(prefix + candidate + suffix) +
                estimate_tokens(SYSTEM_PROMPT)) <= settings.max_tokens

    ticket_text = redacted_text
    if not fits(ticket_text):
        words = ticket_text.split()
        low, high = 0, len(words)
        while low < high:
            mid = (low + high + 1) // 2
            if fits(" ".join(words[:mid]) + notice):
                low = mid
            else:
                high = mid - 1
        ticket_text = " ".join(words[:low]) + notice

    user = prefix + ticket_text + suffix
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]
    total = estimate_tokens(user) + estimate_tokens(SYSTEM_PROMPT)
    return Prompt(messages, total, included)


def _clean_confidence(value: object) -> float:
    try:
        return max(0.0, min(1.0, round(float(value), 2)))
    except (TypeError, ValueError):
        return 0.5


def _mock_draft(chunk: Chunk | None, redacted_text: str) -> str:
    if chunk is None:
        return (
            "Dear Customer,\n\nThank you for contacting support. We could not identify a "
            "policy clause relevant to your query, so we have routed your ticket for manual "
            "review by a senior advisor. You will receive a response shortly.\n\n"
            "Kind regards,\nCustomer Support Team"
        )
    sentences = re.split(r"(?<=[.!?])\s+", chunk.text.strip())
    excerpt = " ".join(sentences[:2]).strip()
    return (
        "Dear Customer,\n\n"
        f"Thank you for your enquiry. Under {chunk.title}, section {chunk.section} "
        f"(page {chunk.page}), the policy states: {excerpt}\n\n"
        "If you would like us to review your specific circumstances, please reply to this "
        "ticket with the relevant dates and documents. We will then confirm the next steps.\n\n"
        "Kind regards,\nCustomer Support Team"
    )


def generate(redacted_text: str, chunks: list[Chunk], retrieval_confidence: float,
             ticket_id: str) -> LLMResult:
    """Generate a grounded JSON draft. Raises LLMError in live mode on failure."""
    started = time.perf_counter()
    prompt = build_messages(redacted_text, chunks)
    if prompt.prompt_tokens > settings.max_tokens:
        raise LLMError(f"Prompt budget exceeded: {prompt.prompt_tokens} > {settings.max_tokens}")

    top = prompt.included_chunks[0] if prompt.included_chunks else None
    citation = top.citation.to_dict() if top else {
        "title": "", "section": "", "page": 0, "last_updated": "", "doc_id": "",
    }

    if settings.use_mock_llm:
        draft = _mock_draft(top, redacted_text)
        confidence = retrieval_confidence
        completion_tokens = estimate_tokens(draft)
        engine = "mock"
        model = f"{settings.model} (mock)"
    else:
        try:
            from openai import OpenAI  # type: ignore

            kwargs = {"api_key": settings.api_key or None}
            if settings.base_url:
                kwargs["base_url"] = settings.base_url
            client = OpenAI(**kwargs)
            response = client.chat.completions.create(
                model=settings.model,
                temperature=settings.temperature,
                max_tokens=settings.max_output_tokens,
                response_format={"type": "json_object"},
                messages=prompt.messages,
            )
            raw = response.choices[0].message.content or "{}"
            payload = json.loads(raw)
            draft = str(payload.get("draft_response", "")).strip()
            if not draft:
                raise LLMError("Live model returned an empty draft_response")
            confidence = _clean_confidence(payload.get("confidence", 0.5))
            source = payload.get("source") or {}
            citation = {
                "title": str(source.get("title", citation["title"])),
                "section": str(source.get("section", citation["section"])),
                "page": source.get("page", citation["page"]),
                "last_updated": str(source.get("last_updated", citation["last_updated"])),
                "doc_id": citation["doc_id"],
            }
            completion_tokens = int(getattr(response.usage, "completion_tokens", 0)
                                    or estimate_tokens(draft))
            engine = "openai"
            model = response.model or settings.model
        except LLMError:
            raise
        except Exception as exc:
            raise LLMError(f"OpenAI call failed: {type(exc).__name__}: {exc}") from exc

    return LLMResult(
        draft_response=draft,
        confidence=confidence,
        source=citation,
        model=model,
        prompt_tokens=prompt.prompt_tokens,
        completion_tokens=completion_tokens,
        latency_ms=round((time.perf_counter() - started) * 1000, 1),
        engine=engine,
    )
