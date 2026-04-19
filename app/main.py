from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.config import settings
from app.schemas import AskRequest, AskResponse, HealthResponse, IngestResponse
from app.services.chunking import chunk_text
from app.services.embeddings import embed_texts
from app.services.llm import generate_answer
from app.services.parsing import parse_document
from app.services.retrieval import retrieve_context
from app.services.synthesis import build_response
from app.services.vector_store import upsert_chunks

app = FastAPI(title="Financial RAG API", version="2.0.0")


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        collection_name=settings.collection_name,
        use_ollama=settings.use_ollama,
        ollama_model=settings.ollama_model,
    )


@app.post("/ingest", response_model=IngestResponse)
async def ingest_documents(files: list[UploadFile] = File(...)) -> IngestResponse:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    saved_files: list[str] = []
    all_ids: list[str] = []
    all_docs: list[str] = []
    all_meta: list[dict] = []

    input_dir = Path("data/input")
    input_dir.mkdir(parents=True, exist_ok=True)

    for upload in files:
        file_path = input_dir / upload.filename
        content = await upload.read()
        file_path.write_bytes(content)
        saved_files.append(upload.filename)

        pages = parse_document(file_path)
        local_chunk_counter = 0

        for page in pages:
            text = page.get("text", "").strip()
            if not text:
                continue

            chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
            for chunk in chunks:
                chunk_id = f"{upload.filename}::page{page['page_number']}::chunk{local_chunk_counter}"
                metadata = {
                    "source_file": upload.filename,
                    "page_number": int(page["page_number"]),
                    "chunk_id": chunk_id,
                }
                all_ids.append(chunk_id)
                all_docs.append(chunk)
                all_meta.append(metadata)
                local_chunk_counter += 1

    if not all_docs:
        raise HTTPException(status_code=400, detail="No readable text found in uploaded files.")

    embeddings = embed_texts(all_docs)
    upsert_chunks(all_ids, all_docs, all_meta, embeddings)

    return IngestResponse(
        files_processed=len(saved_files),
        chunks_created=len(all_docs),
        collection_name=settings.collection_name,
        files=saved_files,
    )


@app.post("/ask", response_model=AskResponse)
def ask_question(payload: AskRequest) -> AskResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    top_k = payload.top_k or settings.top_k_default
    context_blocks = retrieve_context(question, top_k)
    if not context_blocks:
        raise HTTPException(status_code=404, detail="No indexed documents found. Ingest documents first.")

    context_texts = [block["text"] for block in context_blocks]
    answer, method = generate_answer(question, context_texts)
    return build_response(answer, context_blocks, method)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": str(exc), "type": exc.__class__.__name__})
