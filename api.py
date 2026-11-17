"""FastAPI application for document ingestion and streamed RAG chat."""
import json
import logging
from pathlib import Path
from typing import List, Literal, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app_core.settings import FRONTEND_DIR, MAX_UPLOAD_MB, PROJECT_NAME
from app_core.settings import MAX_DATASET_MB
from app_core.usage_tracker import usage_summary
from data_analysis.dataset_service import delete_dataset, list_datasets, plan_and_analyze, save_dataset
from document_ingestion.ingestion_service import ingest_pdf, remove_pdf
from rag_pipeline.answer_generator import AnswerGenerator
from rag_pipeline.context_retrieval import ContextRetriever
from vector_db.lexical_index import list_sources

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rag-api")
app = FastAPI(title=PROJECT_NAME, version="2.0.0")


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    history: List[dict] = Field(default_factory=list)
    mode: Literal["documents", "web", "data"] = "documents"
    dataset: Optional[str] = None


@app.get("/api/health")
async def health():
    return {"status": "ok", "documents": list_sources()}


@app.get("/api/usage")
async def usage():
    return await run_in_threadpool(usage_summary)


@app.get("/api/documents")
async def documents():
    return {"documents": list_sources()}


@app.get("/api/datasets")
async def datasets():
    return {"datasets": await run_in_threadpool(list_datasets)}


@app.post("/api/datasets")
async def upload_datasets(files: List[UploadFile] = File(...)):
    saved = []
    errors = []
    limit = MAX_DATASET_MB * 1024 * 1024
    for file in files:
        filename = Path(file.filename or "dataset.csv").name
        content = await file.read(limit + 1)
        if len(content) > limit:
            errors.append({"filename": filename, "error": f"File exceeds {MAX_DATASET_MB} MB."})
            continue
        try:
            saved.append(await run_in_threadpool(save_dataset, filename, content))
        except ValueError as exc:
            errors.append({"filename": filename, "error": str(exc)})
        except Exception:
            logger.exception("Dataset upload failed for %s", filename)
            errors.append({"filename": filename, "error": "Upload failed. See server logs for details."})
    if not saved and errors:
        raise HTTPException(status_code=400, detail={"errors": errors})
    return {"saved": saved, "errors": errors, "datasets": await run_in_threadpool(list_datasets)}


@app.delete("/api/datasets/{filename}")
async def remove_dataset(filename: str):
    try:
        await run_in_threadpool(delete_dataset, filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"deleted": Path(filename).name, "datasets": await run_in_threadpool(list_datasets)}


@app.post("/api/documents")
async def upload_documents(files: List[UploadFile] = File(...)):
    results = []
    errors = []
    for file in files:
        filename = Path(file.filename or "document.pdf").name
        if not filename.lower().endswith(".pdf"):
            errors.append({"filename": filename, "error": "Only PDF files are supported."})
            continue
        content = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
        if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
            errors.append({"filename": filename, "error": f"File exceeds {MAX_UPLOAD_MB} MB."})
            continue
        try:
            result = await run_in_threadpool(ingest_pdf, filename, content)
            results.append(result)
        except (ValueError, RuntimeError) as exc:
            errors.append({"filename": filename, "error": str(exc)})
        except Exception:
            logger.exception("Document ingestion failed for %s", filename)
            errors.append({"filename": filename, "error": "Ingestion failed. See server logs for details."})
    if not results and errors:
        raise HTTPException(status_code=400, detail={"errors": errors})
    return {"ingested": results, "errors": errors, "documents": list_sources()}


@app.delete("/api/documents/{filename}")
async def delete_document(filename: str):
    filename = Path(filename).name
    if not filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    await run_in_threadpool(remove_pdf, filename)
    return {"deleted": filename, "documents": list_sources()}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=422, detail="Question cannot be blank")
    contexts = []
    analysis = None
    if request.mode == "documents":
        try:
            contexts = await run_in_threadpool(ContextRetriever().retrieve, query)
        except Exception:
            logger.exception("Hybrid retrieval failed")
            raise HTTPException(status_code=503, detail="Retrieval is unavailable. Check the local vector database and embedding model.")
    elif request.mode == "data":
        if not request.dataset:
            raise HTTPException(status_code=400, detail="Choose a spreadsheet to analyze.")
    history = request.history[-8:]

    async def events():
        analysis = None
        try:
            if request.mode == "data":
                yield 'event: status\ndata: {"message":"Calculating from your spreadsheet…"}\n\n'
                analysis, planner_usage = await plan_and_analyze(request.dataset, query)
                if planner_usage:
                    yield f"event: usage\ndata: {json.dumps(planner_usage)}\n\n"
            async for event in AnswerGenerator().stream(query, contexts, history,
                                                         mode=request.mode, analysis=analysis):
                yield event
        except Exception as exc:
            logger.exception("Streaming answer failed")
            if isinstance(exc, (ValueError, RuntimeError)):
                message = str(exc)
            elif request.mode == "data":
                message = "Spreadsheet analysis failed. Check your Groq configuration and dataset."
            elif request.mode == "web":
                message = f"Web research failed ({type(exc).__name__}): {str(exc)[:350]}. Check that GROQ_MODEL supports browser_search."
            else:
                message = "Answer generation failed. Please try again."
            yield f"event: error\ndata: {json.dumps({'message': message[:500]})}\n\n"
            yield "event: done\ndata: {}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no",
        "Connection": "keep-alive",
    })


if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


@app.get("/")
async def index():
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend is not installed")
    return FileResponse(index_file)
