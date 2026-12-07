"""Hybrid policy retrieval: BM25 keyword search with optional OpenAI embeddings.

Returns the top-3 chunks plus source metadata (PRD FR-04) and a machine-estimated
retrieval confidence used by the mock LLM path (PRD §10.4).
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass

from config import DATA_DIR, settings
from models import Chunk

_POLICY_PATH = os.path.join(DATA_DIR, "policies.json")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "has", "have", "hi", "how", "i", "if", "in", "is", "it", "long", "me",
    "my", "of", "on", "or", "our", "please", "the", "their", "them", "there",
    "this", "to", "was", "we", "were", "what", "when", "will", "with", "would",
}

# Lightweight synonym expansion improves recall for insurance phrasing without
# requiring a semantic model. Full embeddings are still available when enabled.
SYNONYMS = {
    "cover": {"covered", "coverage", "covering"},
    "covered": {"cover", "coverage"},
    "coverage": {"cover", "covered"},
    "claim": {"claims"},
    "claims": {"claim"},
    "hospital": {"hospitalisation", "hospitalization", "network"},
    "policy": {"plan"},
    "plan": {"policy"},
    "renewal": {"renew", "renewed"},
    "renew": {"renewal", "renewed"},
    "payment": {"premium", "paid"},
    "premium": {"payment", "paid"},
    "damage": {"damaged"},
    "grace": {"period"},
    "refund": {"refunds"},
}


@dataclass
class RetrievalResult:
    chunks: list[Chunk]
    confidence: float
    matched_terms: list[str]
    engine: str


def tokenize(text: str, expand: bool = True) -> list[str]:
    tokens = [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS and len(t) > 2]
    if not expand:
        return tokens
    expanded = set(tokens)
    for token in tokens:
        expanded.update(SYNONYMS.get(token, set()))
    return sorted(expanded)


def _load_chunks() -> list[Chunk]:
    with open(_POLICY_PATH, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    chunks: list[Chunk] = []
    for policy in payload["policies"]:
        for chunk in policy["chunks"]:
            chunks.append(Chunk(
                doc_id=policy["id"],
                title=policy["title"],
                section=chunk["section"],
                page=chunk["page"],
                last_updated=policy["last_updated"],
                text=chunk["text"],
            ))
    return chunks


CHUNKS: list[Chunk] = _load_chunks()
_CHUNK_TERMS: list[set[str]] = [set(tokenize(c.text)) for c in CHUNKS]
_DF: Counter[str] = Counter()
for _terms in _CHUNK_TERMS:
    _DF.update(_terms)
_AVG_DL = max(1, sum(len(t) for t in _CHUNK_TERMS) / len(_CHUNK_TERMS))
_K1, _B = 1.5, 0.75


def _idf(term: str) -> float:
    n = len(CHUNKS)
    df = _DF.get(term, 0)
    return math.log(1 + (n - df + 0.5) / (df + 0.5))


def _bm25(query_terms: list[str]) -> list[float]:
    scores = []
    for terms in _CHUNK_TERMS:
        tf = Counter(terms)
        dl = max(1, len(terms))
        score = 0.0
        for term in query_terms:
            freq = tf.get(term, 0)
            if not freq:
                continue
            denom = freq + _K1 * (1 - _B + _B * dl / _AVG_DL)
            score += _idf(term) * (freq * (_K1 + 1)) / denom
        scores.append(score)
    return scores


def _embedding_scores(query: str) -> list[float] | None:
    """Optional semantic signal (PRD §12.2). Returns None if unavailable."""
    if not settings.use_embeddings or not settings.api_key:
        return None
    try:
        from openai import OpenAI  # type: ignore

        kwargs = {"api_key": settings.api_key}
        if settings.base_url:
            kwargs["base_url"] = settings.base_url
        client = OpenAI(**kwargs)
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=[query] + [c.text for c in CHUNKS],
        )
        vectors = [item.embedding for item in response.data]
        query_vec, doc_vecs = vectors[0], vectors[1:]

        def cosine(a: list[float], b: list[float]) -> float:
            dot = sum(x * y for x, y in zip(a, b))
            na = math.sqrt(sum(x * x for x in a))
            nb = math.sqrt(sum(y * y for y in b))
            return dot / (na * nb) if na and nb else 0.0

        return [cosine(query_vec, doc) for doc in doc_vecs]
    except Exception:
        return None


def retrieve(text: str, top_k: int | None = None) -> RetrievalResult:
    k = top_k or settings.top_k
    query_terms = tokenize(text)
    if not query_terms:
        return RetrievalResult([], 0.35, [], "bm25")

    bm25 = _bm25(query_terms)
    semantic = _embedding_scores(text)
    engine = "bm25+embeddings" if semantic is not None else "bm25-keyword"

    if semantic is not None:
        max_bm = max(bm25) or 1.0
        combined = [0.6 * (score / max_bm) + 0.4 * max(0.0, sim)
                    for score, sim in zip(bm25, semantic)]
    else:
        combined = bm25

    ranked = sorted(range(len(CHUNKS)), key=lambda i: combined[i], reverse=True)[:k]
    chunks = []
    for i in ranked:
        original = CHUNKS[i]
        # Copy before attaching the request-specific score: CHUNKS is shared
        # across concurrent requests and must not be mutated (NFR-07).
        chunk = Chunk(original.doc_id, original.title, original.section, original.page,
                      original.last_updated, original.text, round(combined[i], 4))
        chunks.append(chunk)

    top = chunks[0] if chunks else None
    matched = sorted(set(query_terms) & _CHUNK_TERMS[ranked[0]]) if top else []
    coverage = len(matched) / max(1, len(query_terms)) if top else 0.0
    top_score = max(0.0, float(bm25[ranked[0]])) if top else 0.0
    confidence = (round(min(0.96, 0.40 + 0.55 * coverage + 0.08 * min(top_score / 5, 1)), 2)
                  if top_score > 0 else 0.35)
    return RetrievalResult(chunks, confidence, matched, engine)


def keywords_for(text: str, limit: int = 5) -> list[str]:
    """Pre-filled keyword search shown in the fallback panel (FR-05)."""
    counts = Counter(tokenize(text, expand=False))
    return [word.capitalize() for word, _ in counts.most_common(limit)]
