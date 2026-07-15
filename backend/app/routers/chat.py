"""Chat endpoint: grounded question answering with citations."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..deps import Deps, get_deps
from ..rag import answer as rag_answer

router = APIRouter(tags=["chat"])


class ChatRequest(BaseModel):
    # min_length=1 -> empty message yields a 422 automatically.
    message: str = Field(..., min_length=1)


class Citation(BaseModel):
    source_file: str
    section: str
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, deps: Deps = Depends(get_deps)) -> dict:
    return rag_answer(
        req.message,
        store=deps.store,
        embed_fn=deps.embed_fn,
        generate_fn=deps.generate_fn,
        settings=deps.settings,
        metrics=deps.metrics,
    )
