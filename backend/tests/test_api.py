"""API-level tests via FastAPI TestClient with a fully offline Deps container.

No OpenAI key and no live Postgres are required: the `client` fixture wires the
app to an in-memory store and stubbed embed/generate functions.
"""
from __future__ import annotations


def test_health_reports_zero_chunks_on_empty_store(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "chunks": 0}


def test_upload_document_ingests_and_counts_chunks(client):
    content = b"# Shipping\n\nOrders ship within 2 business days."
    res = client.post(
        "/documents",
        files={"file": ("shipping.md", content, "text/markdown")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "shipping.md"
    assert body["chunks_ingested"] >= 1
    assert isinstance(body["document_id"], int)


def test_upload_rejects_unsupported_file_type(client):
    res = client.post(
        "/documents",
        files={"file": ("virus.exe", b"whatever", "application/octet-stream")},
    )
    assert res.status_code == 400


def test_upload_rejects_empty_file(client):
    res = client.post(
        "/documents",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert res.status_code == 400


def test_list_documents_after_upload(client):
    client.post(
        "/documents",
        files={"file": ("a.txt", b"Some content about apples.", "text/plain")},
    )
    res = client.get("/documents")
    assert res.status_code == 200
    docs = res.json()
    assert len(docs) == 1
    assert docs[0]["filename"] == "a.txt"


def test_chat_returns_grounded_answer_with_citations(client):
    client.post(
        "/documents",
        files={
            "file": (
                "refund.md",
                b"# Refund Policy\n\nRefunds are issued within 14 days.",
                "text/markdown",
            )
        },
    )
    res = client.post("/chat", json={"message": "How many days for a refund?"})
    assert res.status_code == 200
    body = res.json()
    assert "answer" in body
    assert "citations" in body
    assert isinstance(body["citations"], list)


def test_chat_rejects_empty_message(client):
    res = client.post("/chat", json={"message": ""})
    assert res.status_code == 422


def test_chat_requires_message_field(client):
    res = client.post("/chat", json={})
    assert res.status_code == 422


def test_metrics_endpoint_returns_snapshot(client):
    res = client.get("/metrics")
    assert res.status_code == 200
    body = res.json()
    assert "requests" in body
    assert "estimated_cost_usd" in body
