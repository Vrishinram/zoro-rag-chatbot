"""FastAPI application with WebSocket streaming and RAG document management for Zoro."""

import json
import logging
import shutil
from pathlib import Path
from typing import Any, Dict, List

import httpx
import ollama
from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    ASSISTANT_NAME,
    EMBED_MODEL,
    KNOWLEDGE_DIR,
    MAX_HISTORY,
    MAX_UPLOAD_MB,
    MODEL_NAME,
    OLLAMA_HOST,
    PROJECT_ROOT,
    TOP_K,
)
from app.rag.pipeline import ingest_file, stream_rag_chat
from app.rag.vectorstore import vectorstore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("zoro-main")

app = FastAPI(
    title="Zoro - Santoryu AI Assistant & RAG Dojo",
    description="Local RAG chatbot powered by Ollama llama3.2, nomic-embed-text, and ChromaDB.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = PROJECT_ROOT / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def serve_index() -> FileResponse:
    """Serve the single-page chat application interface."""
    index_file = STATIC_DIR / "index.html"
    return FileResponse(index_file)


@app.get("/api/status")
async def check_status() -> Dict[str, Any]:
    """Check Ollama connectivity, model readiness, and knowledge base stats."""
    client = ollama.AsyncClient(host=OLLAMA_HOST)
    try:
        models_data = await client.list()
        available_models: List[str] = []
        if hasattr(models_data, "models"):
            for m in models_data.models:
                name = getattr(m, "model", None) or getattr(m, "name", None)
                if not name and isinstance(m, dict):
                    name = m.get("model") or m.get("name")
                if name:
                    available_models.append(str(name))
        elif isinstance(models_data, dict) and "models" in models_data:
            available_models = [
                m.get("model") or m.get("name", "") for m in models_data["models"]
            ]

        llm_ready = any(MODEL_NAME in m or m.startswith(MODEL_NAME) for m in available_models)
        embed_ready = any(EMBED_MODEL in m or m.startswith(EMBED_MODEL) for m in available_models)

        total_chunks = vectorstore.collection.count()
        docs = vectorstore.list_documents()

        return {
            "status": "online" if (llm_ready and embed_ready) else "degraded",
            "ollama_host": OLLAMA_HOST,
            "configured_model": MODEL_NAME,
            "embed_model": EMBED_MODEL,
            "llm_ready": llm_ready,
            "embed_ready": embed_ready,
            "available_models": available_models,
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "assistant_name": ASSISTANT_NAME,
        }
    except Exception as exc:
        logger.warning("Status check failed: %s", exc)
        return {
            "status": "offline",
            "ollama_host": OLLAMA_HOST,
            "configured_model": MODEL_NAME,
            "embed_model": EMBED_MODEL,
            "llm_ready": False,
            "embed_ready": False,
            "error": str(exc),
            "assistant_name": ASSISTANT_NAME,
            "total_documents": len(vectorstore.list_documents()),
            "total_chunks": vectorstore.collection.count(),
        }


# ==============================================================================
# Document Management Endpoints (RAG Ingestion)
# ==============================================================================


@app.post("/api/documents/upload")
async def upload_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Upload and ingest a PDF, Excel, or CSV document into the RAG vector store."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    clean_filename = Path(file.filename).name
    suffix = Path(clean_filename).suffix.lower()

    if suffix not in (".pdf", ".xlsx", ".xls", ".csv"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported scroll type '{suffix}'. Zoro only reads PDF, Excel (.xlsx, .xls), and CSV files.",
        )

    # Check file size limit
    target_path = KNOWLEDGE_DIR / clean_filename
    size_bytes = 0
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024

    try:
        with target_path.open("wb") as buffer:
            while chunk := await file.read(1024 * 64):  # 64KB chunks
                size_bytes += len(chunk)
                if size_bytes > max_bytes:
                    target_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds maximum weight limit of {MAX_UPLOAD_MB}MB.",
                    )
                buffer.write(chunk)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to save uploaded file: %s", exc)
        raise HTTPException(status_code=500, detail=f"Failed to store file: {exc}")

    # Process ingestion
    try:
        result = ingest_file(target_path)
        return {
            "status": "success",
            "message": f"Scroll '{clean_filename}' parsed and stored in memory.",
            "file_name": clean_filename,
            "chunks_added": result.get("chunks", 0),
            "source_type": result.get("source_type", suffix[1:]),
            "total_chunks": vectorstore.collection.count(),
        }
    except Exception as exc:
        logger.exception("Failed to ingest document '%s': %s", clean_filename, exc)
        # Clean up failed file
        target_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Blade struck a knot while reading the scroll: {exc}",
        )


@app.get("/api/documents")
async def get_documents() -> Dict[str, Any]:
    """Retrieve list of currently ingested documents in the knowledge base."""
    docs = vectorstore.list_documents()
    return {
        "documents": docs,
        "total_documents": len(docs),
        "total_chunks": vectorstore.collection.count(),
    }


@app.delete("/api/documents/{file_name}")
async def delete_document(file_name: str) -> Dict[str, Any]:
    """Delete a document and all its indexed chunks from ChromaDB and disk."""
    clean_name = Path(file_name).name
    deleted_chunks = vectorstore.delete_document(clean_name)
    return {
        "status": "success",
        "file_name": clean_name,
        "deleted_chunks": deleted_chunks,
        "remaining_chunks": vectorstore.collection.count(),
    }


@app.delete("/api/documents")
async def clear_all_documents() -> Dict[str, Any]:
    """Wipe all documents and vector embeddings from the knowledge base."""
    vectorstore.clear_all()
    # Also clean knowledge directory
    for item in KNOWLEDGE_DIR.iterdir():
        if item.is_file():
            try:
                item.unlink()
            except OSError:
                pass
    return {
        "status": "cleared",
        "message": "All scrolls and intelligence records have been destroyed.",
    }


# ==============================================================================
# Real-Time WebSocket Streaming Endpoint with RAG
# ==============================================================================


@app.websocket("/ws")
async def websocket_chat_endpoint(websocket: WebSocket) -> None:
    """Handle real-time WebSocket connection for streaming RAG chat replies."""
    await websocket.accept()
    logger.info("Crewmate connected to Zoro's dojo via WebSocket.")

    total_docs = len(vectorstore.list_documents())
    await websocket.send_json(
        {
            "type": "welcome",
            "assistant_name": ASSISTANT_NAME,
            "model_name": MODEL_NAME,
            "embed_model": EMBED_MODEL,
            "status": "ready",
            "total_documents": total_docs,
            "message": "Step aboard. Hand over your scrolls or ask your questions.",
        }
    )

    try:
        while True:
            raw_data = await websocket.receive_text()
            try:
                payload = json.loads(raw_data)
            except json.JSONDecodeError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "message": "Corrupted transmission. Speak clearly, crewmate.",
                    }
                )
                continue

            event_type = payload.get("type", "message")

            if event_type == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            if event_type == "clear":
                await websocket.send_json(
                    {
                        "type": "cleared",
                        "message": "Past slate wiped clean. Fresh stance.",
                    }
                )
                continue

            if event_type == "message":
                user_content = payload.get("content", "").strip()
                if not user_content:
                    continue

                client_history = payload.get("history", [])
                formatted_history = []
                for item in client_history[-MAX_HISTORY:]:
                    role = item.get("role")
                    content = item.get("content", "")
                    if role in ("user", "assistant") and content:
                        formatted_history.append({"role": role, "content": content})

                try:
                    # Stream response using RAG pipeline
                    token_gen, citations = await stream_rag_chat(
                        user_query=user_content,
                        history=formatted_history,
                        top_k=TOP_K,
                    )

                    # Notify client streaming has started with citation sources
                    await websocket.send_json(
                        {
                            "type": "start",
                            "role": "assistant",
                            "citations": citations,
                        }
                    )

                    full_response = ""
                    async for token in token_gen:
                        full_response += token
                        await websocket.send_json(
                            {
                                "type": "chunk",
                                "content": token,
                            }
                        )

                    # Send completion event with citations
                    await websocket.send_json(
                        {
                            "type": "done",
                            "full_text": full_response,
                            "citations": citations,
                        }
                    )

                except ollama.ResponseError as err:
                    logger.error("Ollama ResponseError: %s", err)
                    err_msg = (
                        f"Blade missed its mark: {err.error if hasattr(err, 'error') else err}. "
                        f"Make sure model '{MODEL_NAME}' or '{EMBED_MODEL}' is pulled."
                    )
                    await websocket.send_json({"type": "error", "message": err_msg})

                except (httpx.ConnectError, ConnectionRefusedError, OSError) as err:
                    logger.error("Ollama connection error: %s", err)
                    err_msg = (
                        f"Can't reach the training grounds at {OLLAMA_HOST}. "
                        "Make sure your Ollama daemon is running (`ollama serve`)."
                    )
                    await websocket.send_json({"type": "error", "message": err_msg})

                except Exception as err:
                    logger.exception("Unexpected error during RAG stream: %s", err)
                    await websocket.send_json(
                        {
                            "type": "error",
                            "message": f"An unexpected clash occurred: {err}",
                        }
                    )

    except WebSocketDisconnect:
        logger.info("Crewmate disconnected from WebSocket.")
    except Exception as exc:
        logger.warning("WebSocket loop ended: %s", exc)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
