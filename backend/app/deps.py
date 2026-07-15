"""Dependency container and FastAPI providers.

The container bundles the injectable collaborators (vector store, embed/generate
functions, settings, metrics). Tests build a container backed by the in-memory
store and stub functions and attach it to ``app.state.deps`` so no OpenAI key or
live Postgres is ever needed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import Request

from .config import Settings, get_settings
from .metrics import Metrics, metrics as default_metrics
from .providers import EmbedFn, GenerateFn
from .vectorstore import VectorStore


@dataclass
class Deps:
    store: VectorStore
    embed_fn: EmbedFn
    generate_fn: GenerateFn
    settings: Settings
    metrics: Metrics


def build_default_deps(settings: Optional[Settings] = None) -> Deps:
    """Production wiring: pgvector store + real OpenAI functions.

    Built lazily on first request so importing the app never requires an API
    key or database connection.
    """
    settings = settings or get_settings()
    from .providers import make_openai_embed_fn, make_openai_generate_fn
    from .vectorstore import PgVectorStore

    return Deps(
        store=PgVectorStore(),
        embed_fn=make_openai_embed_fn(settings),
        generate_fn=make_openai_generate_fn(settings),
        settings=settings,
        metrics=default_metrics,
    )


def get_deps(request: Request) -> Deps:
    deps = getattr(request.app.state, "deps", None)
    if deps is None:
        deps = build_default_deps()
        request.app.state.deps = deps
    return deps
