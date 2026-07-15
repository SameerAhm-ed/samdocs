"""Ingestion pipeline: load a file -> chunk -> embed -> store.

Chunking targets ~800 tokens with ~100 overlap. Token counting uses tiktoken
when available and falls back to a char/4 heuristic so ingestion still works
fully offline (tests) without downloading encoder vocab.
"""
from __future__ import annotations

import io
from functools import lru_cache
from typing import Callable

from langchain_text_splitters import RecursiveCharacterTextSplitter

from .config import Settings, get_settings
from .vectorstore import ChunkData, VectorStore

EmbedFn = Callable[[list[str]], list[list[float]]]

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".txt"}


@lru_cache(maxsize=1)
def _length_fn() -> Callable[[str], int]:
    try:  # pragma: no cover - depends on tiktoken availability/offline cache
        import tiktoken

        enc = tiktoken.get_encoding("cl100k_base")
        # Force a real encode so an offline download failure trips the fallback.
        enc.encode("warmup")
        return lambda t: len(enc.encode(t))
    except Exception:
        return lambda t: max(1, len(t) // 4)


def _ext(filename: str) -> str:
    dot = filename.rfind(".")
    return filename[dot:].lower() if dot != -1 else ""


def load_text(filename: str, data: bytes) -> str:
    """Extract plain text from supported file bytes."""
    ext = _ext(filename)
    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages).strip()
    if ext in (".md", ".txt"):
        return data.decode("utf-8", errors="replace").strip()
    raise ValueError(f"Unsupported file type: {ext or filename!r}")


def _section_for(chunk: str, index: int) -> str:
    """Best-effort human-readable section label for a chunk."""
    for line in chunk.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            return stripped.lstrip("#").strip() or f"part {index + 1}"
    return f"part {index + 1}"


def chunk_text(text: str, settings: Settings | None = None) -> list[str]:
    settings = settings or get_settings()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=_length_fn(),
        add_start_index=True,
    )
    return [c for c in splitter.split_text(text) if c.strip()]


def ingest_file(
    *,
    store: VectorStore,
    embed_fn: EmbedFn,
    filename: str,
    data: bytes,
    settings: Settings | None = None,
) -> tuple[int, int]:
    """Load, chunk, embed and store a file.

    Returns ``(document_id, chunks_ingested)``.
    """
    settings = settings or get_settings()
    if _ext(filename) not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {_ext(filename) or filename!r}")

    text = load_text(filename, data)
    chunks = chunk_text(text, settings)

    document_id = store.add_document(filename)
    if not chunks:
        return document_id, 0

    embeddings = embed_fn(chunks)
    if len(embeddings) != len(chunks):
        raise RuntimeError("Embedding count does not match chunk count.")

    chunk_records = [
        ChunkData(section=_section_for(c, i), content=c, embedding=emb)
        for i, (c, emb) in enumerate(zip(chunks, embeddings))
    ]
    store.add_chunks(document_id, chunk_records)
    return document_id, len(chunk_records)
