"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  DocumentItem,
  IngestResponse,
  listDocuments,
  uploadDocument,
} from "@/lib/api";

export default function UploadPage() {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<IngestResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const refresh = useCallback(async () => {
    setLoadingDocs(true);
    try {
      setDocs(await listDocuments());
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load documents.");
    } finally {
      setLoadingDocs(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) {
      setError("Please choose a file to upload first.");
      return;
    }
    setUploading(true);
    setError(null);
    setResult(null);
    try {
      const res = await uploadDocument(file);
      setResult(res);
      if (fileRef.current) fileRef.current.value = "";
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <>
      <h1 className="page-title">Upload documents</h1>
      <p className="page-sub">
        Add files to your knowledge base. SamDocs splits them into chunks so you
        can chat with grounded, cited answers.
      </p>

      <section className="card">
        <h2>Add a document</h2>
        <p className="hint">
          Pick a file (PDF, text, markdown, etc.) and ingest it into the index.
        </p>
        <form onSubmit={handleUpload} className="field-row">
          <input ref={fileRef} type="file" aria-label="Document file" />
          <button className="btn" type="submit" disabled={uploading}>
            {uploading ? "Ingesting…" : "Upload & Ingest"}
          </button>
        </form>

        {result && (
          <div className="status ok" role="status">
            Ingested <strong>{result.filename}</strong> — {result.chunks_ingested}{" "}
            chunk{result.chunks_ingested === 1 ? "" : "s"} added.
            <br />
            <small>document_id: {result.document_id}</small>
          </div>
        )}
        {error && (
          <div className="status err" role="alert">
            {error}
          </div>
        )}
      </section>

      <section className="card">
        <h2>Indexed documents</h2>
        <p className="hint">Everything currently available to the chat.</p>
        {loadingDocs ? (
          <p className="empty">Loading…</p>
        ) : docs.length === 0 ? (
          <p className="empty">
            No documents yet. Upload one above to get started.
          </p>
        ) : (
          <ul className="doc-list">
            {docs.map((d) => (
              <li key={d.id}>
                <span className="name">{d.filename}</span>
                <span className="chip">
                  {d.chunks} chunk{d.chunks === 1 ? "" : "s"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
