"""Environment-driven configuration for the AI Copilot prototype.

Defaults are deliberately safe: mock LLM, threshold 0.70, 1,200-token budget.
No secrets are read unless live mode is explicitly enabled.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DEFAULT_DB_PATH = os.path.join(DATA_DIR, "copilot_audit.db")


def _flag(name: str, default: str = "true") -> bool:
    return os.getenv(name, default).strip().lower() not in {"false", "0", "no", "off"}


@dataclass(frozen=True)
class Settings:
    model: str = os.getenv("MODEL", "gpt-4o-mini")
    use_mock_llm: bool = _flag("USE_MOCK_LLM", "true")
    use_embeddings: bool = _flag("USE_EMBEDDINGS", "false")
    api_key: str = os.getenv("OPENAI_API_KEY", "")
    base_url: str = os.getenv("OPENAI_BASE_URL", "")

    confidence_threshold: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.70"))
    high_confidence: float = float(os.getenv("HIGH_CONFIDENCE", "0.85"))
    latency_ceiling_s: float = float(os.getenv("LATENCY_CEILING_S", "2.0"))
    p95_target_s: float = float(os.getenv("P95_TARGET_S", "1.8"))

    max_tokens: int = int(os.getenv("MAX_TOKENS", "1200"))
    max_output_tokens: int = int(os.getenv("MAX_OUTPUT_TOKENS", "300"))
    top_k: int = int(os.getenv("TOP_K", "3"))
    temperature: float = float(os.getenv("TEMPERATURE", "0"))

    # GPT-4o mini list pricing assumption (USD / 1K tokens) — verify before ROI claims.
    cost_per_1k_input: float = float(os.getenv("COST_PER_1K_INPUT", "0.00015"))
    cost_per_1k_output: float = float(os.getenv("COST_PER_1K_OUTPUT", "0.0006"))

    db_path: str = os.getenv("AUDIT_DB_PATH", DEFAULT_DB_PATH)
    baseline_response_hours: float = float(os.getenv("BASELINE_RESPONSE_HOURS", "48"))


settings = Settings()
