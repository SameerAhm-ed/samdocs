"""Vector store abstraction.

``VectorStore`` is the interface the rest of the app depends on. Two
implementations are provided:

* ``PgVectorStore`` — real persistence via SQLAlchemy + pgvector.
* ``InMemoryVectorStore`` — a dependency-free fake used by tests so the suite
  runs offline with no live Postgres.

Both own persistence of documents *and* chunks so the fake never needs a DB.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Protocol


@dataclass
class ChunkData:
    """A chunk ready to be stored: text + section label + embedding vector."""

    section: str
    content: str
    embedding: list[float]


@dataclass
class Hit:
    """A retrieval result."""

    source_file: str
    section: str
    content: str
    distance: float  # cosine distance: 0 = identical, higher = less similar


class VectorStore(Protocol):
    def add_document(self, filename: str) -> int: ...

    def add_chunks(self, document_id: int, chunks: list[ChunkData]) -> int: ...

    def list_documents(self) -> list[dict]: ...

    def count_chunks(self) -> int: ...

    def search(self, embedding: list[float], k: int) -> list[Hit]: ...


def _cosine_distance(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 1.0
    return 1.0 - (dot / (na * nb))


# --------------------------------------------------------------------------- #
# In-memory fake (tests / local dev without Postgres)
# --------------------------------------------------------------------------- #
@dataclass
class _MemDoc:
    id: int
    filename: str


@dataclass
class _MemChunk:
    document_id: int
    section: str
    content: str
    embedding: list[float]


@dataclass
class InMemoryVectorStore:
    _docs: list[_MemDoc] = field(default_factory=list)
    _chunks: list[_MemChunk] = field(default_factory=list)
    _next_id: int = 1

    def add_document(self, filename: str) -> int:
        doc = _MemDoc(id=self._next_id, filename=filename)
        self._next_id += 1
        self._docs.append(doc)
        return doc.id

    def add_chunks(self, document_id: int, chunks: list[ChunkData]) -> int:
        for c in chunks:
            self._chunks.append(
                _MemChunk(document_id, c.section, c.content, list(c.embedding))
            )
        return len(chunks)

    def list_documents(self) -> list[dict]:
        counts: dict[int, int] = {}
        for c in self._chunks:
            counts[c.document_id] = counts.get(c.document_id, 0) + 1
        return [
            {"id": d.id, "filename": d.filename, "chunks": counts.get(d.id, 0)}
            for d in self._docs
        ]

    def count_chunks(self) -> int:
        return len(self._chunks)

    def search(self, embedding: list[float], k: int) -> list[Hit]:
        filename_by_doc = {d.id: d.filename for d in self._docs}
        scored = [
            Hit(
                source_file=filename_by_doc.get(c.document_id, "unknown"),
                section=c.section,
                content=c.content,
                distance=_cosine_distance(embedding, c.embedding),
            )
            for c in self._chunks
        ]
        scored.sort(key=lambda h: h.distance)
        return scored[:k]


# --------------------------------------------------------------------------- #
# Real pgvector-backed store
# --------------------------------------------------------------------------- #
class PgVectorStore:
    """Persists documents/chunks in Postgres using pgvector cosine distance.

    ``session_factory`` returns a new SQLAlchemy ``Session`` per call
    (defaults to :func:`app.db.get_session`).
    """

    def __init__(self, session_factory: Callable[[], "object"] | None = None):
        if session_factory is None:
            from .db import get_session

            session_factory = get_session
        self._session_factory = session_factory

    def add_document(self, filename: str) -> int:
        from .models import Document

        with self._session_factory() as session:
            doc = Document(filename=filename)
            session.add(doc)
            session.commit()
            session.refresh(doc)
            return doc.id

    def add_chunks(self, document_id: int, chunks: list[ChunkData]) -> int:
        from .models import Chunk

        with self._session_factory() as session:
            session.add_all(
                [
                    Chunk(
                        document_id=document_id,
                        section=c.section,
                        content=c.content,
                        embedding=c.embedding,
                    )
                    for c in chunks
                ]
            )
            session.commit()
            return len(chunks)

    def list_documents(self) -> list[dict]:
        from sqlalchemy import func, select

        from .models import Chunk, Document

        with self._session_factory() as session:
            stmt = (
                select(Document.id, Document.filename, func.count(Chunk.id))
                .outerjoin(Chunk, Chunk.document_id == Document.id)
                .group_by(Document.id, Document.filename)
                .order_by(Document.id)
            )
            return [
                {"id": did, "filename": fname, "chunks": int(cnt)}
                for did, fname, cnt in session.execute(stmt).all()
            ]

    def count_chunks(self) -> int:
        from sqlalchemy import func, select

        from .models import Chunk

        with self._session_factory() as session:
            return int(session.execute(select(func.count(Chunk.id))).scalar_one())

    def search(self, embedding: list[float], k: int) -> list[Hit]:
        from sqlalchemy import select

        from .models import Chunk, Document

        with self._session_factory() as session:
            distance = Chunk.embedding.cosine_distance(embedding)
            stmt = (
                select(Document.filename, Chunk.section, Chunk.content, distance)
                .join(Document, Document.id == Chunk.document_id)
                .order_by(distance)
                .limit(k)
            )
            return [
                Hit(source_file=fname, section=section, content=content, distance=float(dist))
                for fname, section, content, dist in session.execute(stmt).all()
            ]
