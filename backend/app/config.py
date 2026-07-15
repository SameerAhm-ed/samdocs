"""Application settings loaded from environment variables.

No secrets are hardcoded. Values come from the process environment so the same
image works in dev, test and prod. Tests can construct ``Settings`` directly
with overrides instead of touching the environment.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class Settings:
    # Secrets / infra (never hardcode real values)
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "")
    )

    # Models (fixed by the shared contract)
    chat_model: str = field(default_factory=lambda: os.getenv("CHAT_MODEL", "gpt-4o-mini"))
    embed_model: str = field(
        default_factory=lambda: os.getenv("EMBED_MODEL", "text-embedding-3-small")
    )
    embed_dim: int = field(default_factory=lambda: int(os.getenv("EMBED_DIM", "1536")))

    # Chunking
    chunk_size: int = field(default_factory=lambda: int(os.getenv("CHUNK_SIZE", "800")))
    chunk_overlap: int = field(default_factory=lambda: int(os.getenv("CHUNK_OVERLAP", "100")))

    # Retrieval
    top_k: int = field(default_factory=lambda: int(os.getenv("TOP_K", "4")))
    # Max cosine distance (0=identical, 2=opposite) for a chunk to count as
    # relevant. Above this we refuse instead of hallucinating.
    max_distance: float = field(default_factory=lambda: float(os.getenv("MAX_DISTANCE", "0.6")))

    # Pricing (USD per 1M tokens) for rough cost estimation only.
    chat_input_price: float = 0.15
    chat_output_price: float = 0.60
    embed_price: float = 0.02


def get_settings() -> Settings:
    return Settings()
