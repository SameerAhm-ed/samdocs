"""Ingestion pipeline: load -> chunk -> embed -> store. Fully offline."""
from __future__ import annotations

import pytest

from app.ingest import chunk_text, ingest_file, load_text
from app.vectorstore import InMemoryVectorStore

from .conftest import fake_embed_fn


def test_load_text_reads_markdown():
    text = load_text("notes.md", b"# Title\n\nSome body text.")
    assert "Title" in text
    assert "Some body text." in text


def test_load_text_rejects_unsupported_extension():
    with pytest.raises(ValueError):
        load_text("archive.zip", b"binary-ish")


def test_chunk_text_splits_long_text(settings):
    long_text = "word " * 2000  # long enough to force multiple chunks
    chunks = chunk_text(long_text, settings)
    assert len(chunks) > 1
    assert all(c.strip() for c in chunks)


def test_ingest_file_stores_chunks_with_embeddings(store: InMemoryVectorStore, settings):
    content = b"# Refund Policy\n\nRefunds are issued within 14 days of purchase."
    document_id, n_chunks = ingest_file(
        store=store,
        embed_fn=fake_embed_fn,
        filename="policy.md",
        data=content,
        settings=settings,
    )
    assert document_id == 1
    assert n_chunks >= 1
    assert store.count_chunks() == n_chunks

    docs = store.list_documents()
    assert docs == [{"id": document_id, "filename": "policy.md", "chunks": n_chunks}]


def test_ingest_file_rejects_unsupported_type(store: InMemoryVectorStore, settings):
    with pytest.raises(ValueError):
        ingest_file(
            store=store,
            embed_fn=fake_embed_fn,
            filename="malware.exe",
            data=b"whatever",
            settings=settings,
        )
