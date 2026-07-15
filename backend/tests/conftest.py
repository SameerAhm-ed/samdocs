"""Shared offline test fixtures.

Nothing here touches OpenAI or Postgres. The embed function is a deterministic
fake (hash-based) so the same text always yields the same vector, and the
generate function is a stub the individual tests configure via monkeypatch or
by passing a fixed answer.
"""
from __future__ import annotations

import hashlib
from typing import Callable

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.deps import Deps
from app.main import create_app
from app.metrics import Metrics
from app.providers import LLMResult
from app.vectorstore import InMemoryVectorStore

EMBED_DIM = 16


def fake_embed_fn(texts: list[str]) -> list[list[float]]:
    """Deterministic, dependency-free embedding: hash each text into a vector."""
    vectors = []
    for text in texts:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        vectors.append([b / 255.0 for b in digest[:EMBED_DIM]])
    return vectors


def make_stub_generate_fn(answer_text: str = "stub answer") -> Callable[[str, str], LLMResult]:
    def _generate(system: str, user: str) -> LLMResult:
        return LLMResult(text=answer_text, prompt_tokens=10, completion_tokens=5)

    return _generate


@pytest.fixture
def settings() -> Settings:
    return Settings(
        openai_api_key="test-key-not-used",
        database_url="",
        embed_dim=EMBED_DIM,
        max_distance=0.6,
        top_k=4,
    )


@pytest.fixture
def store() -> InMemoryVectorStore:
    return InMemoryVectorStore()


@pytest.fixture
def deps(store, settings) -> Deps:
    return Deps(
        store=store,
        embed_fn=fake_embed_fn,
        generate_fn=make_stub_generate_fn("Here is the grounded answer. [1]"),
        settings=settings,
        metrics=Metrics(),
    )


@pytest.fixture
def client(deps) -> TestClient:
    app = create_app(deps=deps)
    return TestClient(app)
