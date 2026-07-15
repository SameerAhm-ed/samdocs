"""FastAPI application factory and entrypoint."""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .deps import Deps, get_deps
from .metrics import metrics
from .routers import chat, docs


def create_app(deps: Optional[Deps] = None) -> FastAPI:
    """Build the app. Pass ``deps`` to inject a test/offline container."""
    app = FastAPI(title="SamDocs", version="0.1.0")
    app.state.deps = deps

    # CORS: allow-all for dev (frontend on a different origin).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health(deps: Deps = Depends(get_deps)) -> dict:
        return {"status": "ok", "chunks": deps.store.count_chunks()}

    @app.get("/metrics")
    async def get_metrics() -> dict:
        return metrics.snapshot()

    app.include_router(docs.router)
    app.include_router(chat.router)
    return app


app = create_app()
