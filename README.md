<p align="center">
  <img src="assets/sa-logo.svg" width="128" height="128" alt="SamDocs logo" />
</p>

<h1 align="center">SamDocs</h1>

<p align="center">
  <a href="https://github.com/SameerAhm-ed/samdocs/actions/workflows/ci.yml">
    <img src="https://github.com/SameerAhm-ed/samdocs/actions/workflows/ci.yml/badge.svg" alt="CI status" />
  </a>
</p>

SamDocs is a RAG-as-a-service app you can run entirely on your own machine. Upload
your documents, and it splits, embeds, and stores them in Postgres with pgvector.
When you ask a question, it retrieves the relevant passages and answers from them,
with citations back to the source, so you can check where each answer came from.

## Tech

FastAPI, LangChain, OpenAI, PostgreSQL/pgvector, Next.js, TypeScript, Docker.

## Run locally

You need Docker and an OpenAI API key.

```bash
cp .env.example .env
# open .env and set OPENAI_API_KEY
docker compose up
```

Then open the frontend at http://localhost:3000. The API runs at http://localhost:8000.

## Architecture

```mermaid
flowchart LR
    Browser --> Next[Next.js frontend]
    Next --> API[FastAPI backend]
    API --> PG[(pgvector)]
    API --> OpenAI[OpenAI API]
```

The browser talks to the Next.js frontend, which calls the FastAPI backend. The
backend stores and retrieves embeddings from pgvector and uses OpenAI for
embeddings and chat completions.

---

Built by Sameer Ahmed &middot;
[GitHub](https://github.com/SameerAhm-ed) &middot;
[LinkedIn](https://www.linkedin.com/in/sameerahm-ed/)
