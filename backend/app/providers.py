"""OpenAI-backed embed and generate functions.

These are the *real* implementations. They are created lazily and injected into
the app at startup, so tests can substitute stubs and never import the OpenAI
client or need an API key.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .config import Settings, get_settings

# Injectable function signatures used throughout the app:
#   EmbedFn:    (texts: list[str]) -> list[list[float]]
#   GenerateFn: (system: str, user: str) -> LLMResult
EmbedFn = Callable[[list[str]], list[list[float]]]


@dataclass
class LLMResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


GenerateFn = Callable[[str, str], LLMResult]


def make_openai_embed_fn(settings: Optional[Settings] = None) -> EmbedFn:
    settings = settings or get_settings()
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)

    def embed(texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        resp = client.embeddings.create(input=texts, model=settings.embed_model)
        # resp.data preserves input order (each item carries its index)
        ordered = sorted(resp.data, key=lambda d: d.index)
        return [d.embedding for d in ordered]

    return embed


def make_openai_generate_fn(settings: Optional[Settings] = None) -> GenerateFn:
    settings = settings or get_settings()
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)

    def generate(system: str, user: str) -> LLMResult:
        resp = client.chat.completions.create(
            model=settings.chat_model,
            temperature=0,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        text = resp.choices[0].message.content or ""
        usage = resp.usage
        return LLMResult(
            text=text,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
        )

    return generate
