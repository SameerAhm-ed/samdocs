"""Simple in-memory metrics: per-request latency, tokens and estimated cost.

Not persistent and not thread-safe-critical (GIL-guarded increments); intended
as lightweight observability for a single-process dev deployment.
"""
from __future__ import annotations

import threading
from dataclasses import asdict, dataclass, field

from .config import Settings, get_settings


@dataclass
class Metrics:
    requests: int = 0
    total_latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    embed_tokens: int = 0
    estimated_cost_usd: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def __post_init__(self):
        self._settings: Settings = get_settings()

    def record(
        self,
        latency_ms: float,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        embed_tokens: int = 0,
    ) -> float:
        """Record one request and return its estimated cost in USD."""
        s = self._settings
        cost = (
            prompt_tokens * s.chat_input_price
            + completion_tokens * s.chat_output_price
            + embed_tokens * s.embed_price
        ) / 1_000_000.0
        with self._lock:
            self.requests += 1
            self.total_latency_ms += latency_ms
            self.prompt_tokens += prompt_tokens
            self.completion_tokens += completion_tokens
            self.embed_tokens += embed_tokens
            self.estimated_cost_usd += cost
        return cost

    def snapshot(self) -> dict:
        with self._lock:
            avg = self.total_latency_ms / self.requests if self.requests else 0.0
            return {
                "requests": self.requests,
                "avg_latency_ms": round(avg, 2),
                "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens,
                "embed_tokens": self.embed_tokens,
                "estimated_cost_usd": round(self.estimated_cost_usd, 6),
            }


# Module-level singleton used by the app.
metrics = Metrics()
