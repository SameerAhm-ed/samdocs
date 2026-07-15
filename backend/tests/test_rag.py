"""RAG answering: retrieve -> ground -> generate -> cite. Fully offline."""
from __future__ import annotations

from app.ingest import ingest_file
from app.providers import LLMResult
from app.rag import REFUSAL_ANSWER, answer
from app.vectorstore import InMemoryVectorStore

from .conftest import fake_embed_fn, make_stub_generate_fn


def _seed(store: InMemoryVectorStore, settings) -> None:
    ingest_file(
        store=store,
        embed_fn=fake_embed_fn,
        filename="refund-policy.md",
        data=b"# Refund Policy\n\nRefunds are issued within 14 days of purchase, no questions asked.",
        settings=settings,
    )


def test_answer_returns_grounded_answer_with_citations(store, settings):
    _seed(store, settings)
    generate_fn = make_stub_generate_fn("You can get a refund within 14 days. [1]")

    result = answer(
        "What is the refund window?",
        store=store,
        embed_fn=fake_embed_fn,
        generate_fn=generate_fn,
        settings=settings,
    )

    assert "14 days" in result["answer"]
    assert len(result["citations"]) >= 1
    assert result["citations"][0]["source_file"] == "refund-policy.md"


def test_answer_refuses_when_llm_says_it_does_not_know(store, settings):
    _seed(store, settings)
    generate_fn = make_stub_generate_fn(REFUSAL_ANSWER)

    result = answer(
        "What is the refund window?",
        store=store,
        embed_fn=fake_embed_fn,
        generate_fn=generate_fn,
        settings=settings,
    )

    assert result["answer"] == REFUSAL_ANSWER
    assert result["citations"] == []


def test_answer_refuses_without_calling_llm_when_nothing_relevant(store, settings):
    _seed(store, settings)
    calls: list[str] = []

    def spy_generate(system: str, user: str) -> LLMResult:
        calls.append(user)
        return LLMResult(text="should not be reached")

    # An embedding far from anything stored should score above max_distance
    # for every chunk, since fake_embed_fn is hash-based and unrelated text
    # hashes to an unrelated vector.
    result = answer(
        "completely unrelated cooking recipe query xyz",
        store=store,
        embed_fn=lambda texts: [[0.0] * 16 for _ in texts],
        generate_fn=spy_generate,
        settings=settings,
    )

    assert result["answer"] == REFUSAL_ANSWER
    assert result["citations"] == []
    assert calls == []  # confirms the LLM was never called
