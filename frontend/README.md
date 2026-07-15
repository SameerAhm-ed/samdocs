# SamDocs — Frontend

The frontend for **SamDocs**, a RAG-as-a-Service app by **Sameer Ahmed**. Upload
documents, then chat with answers grounded in them and shown with citations.

Built with **Next.js (App Router) + TypeScript**, theme-aware (light/dark).

## Requirements

- Node.js 18.18+ (tested on Node 20/24)
- A running SamDocs backend (see `NEXT_PUBLIC_API_URL`)

## Configuration

The UI reads the backend base URL from `NEXT_PUBLIC_API_URL`
(defaults to `http://localhost:8000`).

```bash
cp .env.example .env.local   # then edit if your backend runs elsewhere
```

## Run locally

```bash
npm install
npm run dev      # http://localhost:3000
```

## Build & start (production)

```bash
npm run build
npm run start    # http://localhost:3000
```

## Docker

```bash
docker build -t samdocs-frontend .
docker run -p 3000:3000 -e NEXT_PUBLIC_API_URL=http://localhost:8000 samdocs-frontend
```

## Pages

- `/` — Upload view: choose a file, POST it to `/documents`, see the ingest
  result and the list of indexed documents (`GET /documents`).
- `/chat` — Chat view: send a message to `/chat` and read the grounded answer
  with its citations (source file + snippet).

## Backend API contract

| Method | Endpoint     | Body                     | Response                                              |
| ------ | ------------ | ------------------------ | ---------------------------------------------------- |
| GET    | `/health`    | —                        | `{ status, chunks }`                                 |
| POST   | `/documents` | multipart field `file`   | `{ document_id, filename, chunks_ingested }`         |
| GET    | `/documents` | —                        | `[{ id, filename, chunks }]`                         |
| POST   | `/chat`      | `{ message }`            | `{ answer, citations: [{ source_file, section, snippet }] }` |

---

Built by Sameer Ahmed · [GitHub](https://github.com/SameerAhm-ed) · [LinkedIn](https://www.linkedin.com/in/sameerahm-ed/)
