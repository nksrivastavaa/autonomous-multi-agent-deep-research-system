from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.core.schemas import QueryRequest, QueryResponse
from app.embeddings.provider import get_embedding_provider
from app.orchestrator.engine import orchestrator
from app.tools.document_loader import chunk_text, load_upload

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest) -> QueryResponse:
    return await orchestrator.run(request.query, request.user_id)


@router.post("/query/stream")
async def query_stream(request: QueryRequest) -> StreamingResponse:
    return StreamingResponse(orchestrator.stream(request.query, request.user_id), media_type="text/event-stream")


@router.post("/documents/load")
async def load_document(file: UploadFile = File(...)) -> dict[str, int | list[str]]:
    try:
        text, metadata = await load_upload(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    embeddings = get_embedding_provider()
    await orchestrator.startup()
    chunks = chunk_text(text)
    vectors = await embeddings.embed(chunks)
    ids = orchestrator.store.add(chunks, vectors, [metadata for _ in chunks])
    return {"chunks": len(chunks), "document_ids": ids}
