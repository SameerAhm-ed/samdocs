"""Document endpoints: upload/ingest and list."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from ..deps import Deps, get_deps
from ..ingest import SUPPORTED_EXTENSIONS, ingest_file

router = APIRouter(tags=["documents"])


def _ext(filename: str) -> str:
    dot = filename.rfind(".")
    return filename[dot:].lower() if dot != -1 else ""


@router.post("/documents")
async def upload_document(
    file: UploadFile = File(...),
    deps: Deps = Depends(get_deps),
) -> dict:
    filename = file.filename or ""
    if _ext(filename) not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        document_id, chunks = ingest_file(
            store=deps.store,
            embed_fn=deps.embed_fn,
            filename=filename,
            data=data,
            settings=deps.settings,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "document_id": document_id,
        "filename": filename,
        "chunks_ingested": chunks,
    }


@router.get("/documents")
async def list_documents(deps: Deps = Depends(get_deps)) -> list[dict]:
    return deps.store.list_documents()
