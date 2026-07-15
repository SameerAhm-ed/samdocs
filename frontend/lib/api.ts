// Typed fetch client for the SamDocs backend.
// The API base URL comes from NEXT_PUBLIC_API_URL, defaulting to localhost:8000.

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

// ---- Shared API contract types ----

export interface HealthResponse {
  status: string;
  chunks: number;
}

export interface IngestResponse {
  document_id: string;
  filename: string;
  chunks_ingested: number;
}

export interface DocumentItem {
  id: string;
  filename: string;
  chunks: number;
}

export interface Citation {
  source_file: string;
  section: string;
  snippet: string;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
}

// ---- Error helper ----

async function toError(res: Response): Promise<Error> {
  let detail = "";
  try {
    const body = await res.text();
    detail = body ? ` — ${body}` : "";
  } catch {
    /* ignore */
  }
  return new Error(`Request failed (${res.status} ${res.statusText})${detail}`);
}

// ---- Endpoints ----

// GET /health -> { status, chunks }
export async function getHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
  if (!res.ok) throw await toError(res);
  return res.json();
}

// POST /documents (multipart form field "file") -> { document_id, filename, chunks_ingested }
export async function uploadDocument(file: File): Promise<IngestResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_URL}/documents`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw await toError(res);
  return res.json();
}

// GET /documents -> [{ id, filename, chunks }]
export async function listDocuments(): Promise<DocumentItem[]> {
  const res = await fetch(`${API_URL}/documents`, { cache: "no-store" });
  if (!res.ok) throw await toError(res);
  return res.json();
}

// POST /chat { message } -> { answer, citations: [{ source_file, section, snippet }] }
export async function sendChat(message: string): Promise<ChatResponse> {
  const res = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
  if (!res.ok) throw await toError(res);
  return res.json();
}
