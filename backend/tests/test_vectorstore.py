"""InMemoryVectorStore: the offline fake used everywhere else in the suite."""
from __future__ import annotations

from app.vectorstore import ChunkData, InMemoryVectorStore


def test_add_document_assigns_incrementing_ids():
    store = InMemoryVectorStore()
    id1 = store.add_document("a.txt")
    id2 = store.add_document("b.txt")
    assert id1 == 1
    assert id2 == 2


def test_add_chunks_and_count():
    store = InMemoryVectorStore()
    doc_id = store.add_document("a.txt")
    n = store.add_chunks(
        doc_id,
        [
            ChunkData(section="intro", content="hello world", embedding=[1.0, 0.0]),
            ChunkData(section="body", content="more text", embedding=[0.0, 1.0]),
        ],
    )
    assert n == 2
    assert store.count_chunks() == 2


def test_list_documents_reports_chunk_counts():
    store = InMemoryVectorStore()
    doc_id = store.add_document("a.txt")
    store.add_chunks(doc_id, [ChunkData(section="s", content="c", embedding=[1.0, 0.0])])
    docs = store.list_documents()
    assert docs == [{"id": doc_id, "filename": "a.txt", "chunks": 1}]


def test_search_ranks_by_cosine_similarity():
    store = InMemoryVectorStore()
    doc_id = store.add_document("a.txt")
    store.add_chunks(
        doc_id,
        [
            ChunkData(section="close", content="near", embedding=[1.0, 0.0]),
            ChunkData(section="far", content="far away", embedding=[0.0, 1.0]),
        ],
    )
    hits = store.search([1.0, 0.0], k=2)
    assert hits[0].section == "close"
    assert hits[0].distance < hits[1].distance


def test_search_respects_k():
    store = InMemoryVectorStore()
    doc_id = store.add_document("a.txt")
    store.add_chunks(
        doc_id,
        [ChunkData(section=str(i), content=str(i), embedding=[float(i), 0.0]) for i in range(5)],
    )
    hits = store.search([0.0, 0.0], k=2)
    assert len(hits) == 2
