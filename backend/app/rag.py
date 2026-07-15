"""Retrieval-augmented answering: retrieve -> ground -> generate -> cite.

Everything external is injected (``store``, ``embed_fn``, ``generate_fn``) so
this is fully unit-testable offline.
"""
from __future__ import annotations

import time
from typing import Callable, Optional

from .config import Settings, get_settings
from .metrics import Metrics, metrics as default_metrics
from .providers import GenerateFn, LLMResult
from .vectorstore import Hit, VectorStore

EmbedFn = Callable[[list[str]], list[list[float]]]

REFUSAL_ANSWER = (
    "I don't know based on the provided documents. That information does not "
    "appear in the uploaded documents."
)

SYSTEM_PROMPT = (
    "You are SamDocs, a question-answering assistant that answers ONLY using the "
    "provided context extracted from the user's uploaded documents.\n"
    "Rules:\n"
    "- Use only facts found in the context below. Do not use outside knowledge.\n"
    "- If the answer is not contained in the context, reply exactly: "
    f'"{REFUSAL_ANSWER}"\n'
    "- Cite the sources you used by their [source_file] where relevant.\n"
    "- Be concise and accurate."
)

_SNIPPET_LEN = 240


def _snippet(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= _SNIPPET_LEN else text[:_SNIPPET_LEN].rstrip() + "..."


def _build_context(hits: list[Hit]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        blocks.append(
            f"[{i}] source_file: {h.source_file} | section: {h.section}\n{h.content}"
        )
    return "\n\n".join(blocks)


def _looks_like_refusal(text: str) -> bool:
    low = text.strip().lower()
    return (
        not low
        or "i don't know" in low
        or "i do not know" in low
        or "not appear in the uploaded documents" in low
        or "not in the documents" in low
    )


def answer(
    message: str,
    *,
    store: VectorStore,
    embed_fn: EmbedFn,
    generate_fn: GenerateFn,
    settings: Optional[Settings] = None,
    metrics: Optional[Metrics] = None,
) -> dict:
    """Answer ``message`` grounded in the store; return {answer, citations}."""
    settings = settings or get_settings()
    metrics = metrics if metrics is not None else default_metrics
    start = time.perf_counter()

    query_embedding = embed_fn([message])[0]
    hits = store.search(query_embedding, settings.top_k)
    relevant = [h for h in hits if h.distance <= settings.max_distance]

    # Nothing relevant retrieved -> honest refusal, no LLM call, no citations.
    if not relevant:
        latency_ms = (time.perf_counter() - start) * 1000.0
        metrics.record(latency_ms=latency_ms)
        return {"answer": REFUSAL_ANSWER, "citations": []}

    context = _build_context(relevant)
    user_prompt = f"Context:\n{context}\n\nQuestion: {message}"
    result: LLMResult = generate_fn(SYSTEM_PROMPT, user_prompt)

    if _looks_like_refusal(result.text):
        answer_text = REFUSAL_ANSWER if not result.text.strip() else result.text
        citations: list[dict] = []
    else:
        answer_text = result.text
        citations = [
            {
                "source_file": h.source_file,
                "section": h.section,
                "snippet": _snippet(h.content),
            }
            for h in relevant
        ]

    latency_ms = (time.perf_counter() - start) * 1000.0
    metrics.record(
        latency_ms=latency_ms,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
    )
    return {"answer": answer_text, "citations": citations}
