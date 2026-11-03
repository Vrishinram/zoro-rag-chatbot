"""FastAPI application with WebSocket streaming, RAG pipeline, and API Key Security for Zoro."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import ollama
from fastapi import (
    Depends,
    FastAPI,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    API_KEY,
    ASSISTANT_NAME,
    EMBED_MODEL,
    GROQ_API_KEY,
    KNOWLEDGE_DIR,
    LLM_PROVIDER,
    MAX_HISTORY,
    MAX_UPLOAD_MB,
    MODEL_NAME,
    OLLAMA_HOST,
    OPENAI_API_KEY,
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
    description="Local & Cloud RAG chatbot powered by Ollama llama3.2 / Groq with API key access control.",
    version="2.1.0",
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


def require_api_key(
    request: Request,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    query_key: Optional[str] = Query(None, alias="api_key"),
) -> bool:
    """Validate API key if configured. If API_KEY is empty, allows open local access."""
    if not API_KEY:
        return True

    auth_header = request.headers.get("Authorization", "")
    bearer_token = auth_header.replace("Bearer ", "").strip() if auth_header.startswith("Bearer ") else ""

    provided_key = (x_api_key or query_key or bearer_token or "").strip()
    if provided_key != API_KEY:
        logger.warning("Unauthorized access attempt from %s", request.client.host if request.client else "unknown")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Blade blocked: Invalid or missing API key. Provide X-API-Key header or ?api_key query parameter.",
        )
    return True


@app.get("/")
async def serve_index() -> FileResponse:
    """Serve the single-page chat application interface."""
    index_file = STATIC_DIR / "index.html"
    return FileResponse(index_file)


@app.get("/api/auth/status")
async def get_auth_status() -> Dict[str, Any]:
    """Report whether an API key is required to access this instance."""
    return {
        "auth_required": bool(API_KEY),
        "llm_provider": LLM_PROVIDER,
        "has_groq_key": bool(GROQ_API_KEY),
        "has_openai_key": bool(OPENAI_API_KEY),
    }


@app.post("/api/auth/verify")
async def verify_key(payload: Dict[str, str]) -> Dict[str, Any]:
    """Verify an API key submitted from the client settings UI."""
    key = payload.get("api_key", "").strip()
    if not API_KEY:
        return {"valid": True, "message": "No API key required on this local dojo."}
    if key == API_KEY:
        return {"valid": True, "message": "Access granted. Welcome aboard, crewmate."}
    return {"valid": False, "message": "Invalid passkey. Blade deflected."}


@app.get("/api/status")
async def check_status(authenticated: bool = Depends(require_api_key)) -> Dict[str, Any]:
    """Check LLM and Vector DB connectivity and readiness."""
    total_chunks = vectorstore.collection.count()
    docs = vectorstore.list_documents()

    if LLM_PROVIDER == "groq":
        return {
            "status": "online" if GROQ_API_KEY else "key_missing",
            "provider": "groq",
            "configured_model": "llama-3.2-3b-preview",
            "embed_model": EMBED_MODEL,
            "llm_ready": bool(GROQ_API_KEY),
            "embed_ready": True,
            "auth_required": bool(API_KEY),
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "assistant_name": ASSISTANT_NAME,
        }
    elif LLM_PROVIDER == "openai":
        return {
            "status": "online" if OPENAI_API_KEY else "key_missing",
            "provider": "openai",
            "configured_model": "gpt-4o-mini",
            "embed_model": EMBED_MODEL,
            "llm_ready": bool(OPENAI_API_KEY),
            "embed_ready": True,
            "auth_required": bool(API_KEY),
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "assistant_name": ASSISTANT_NAME,
        }

    # Default Local Ollama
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

        return {
            "status": "online" if (llm_ready and embed_ready) else "degraded",
            "provider": "ollama",
            "ollama_host": OLLAMA_HOST,
            "configured_model": MODEL_NAME,
            "embed_model": EMBED_MODEL,
            "llm_ready": llm_ready,
            "embed_ready": embed_ready,
            "auth_required": bool(API_KEY),
            "available_models": available_models,
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "assistant_name": ASSISTANT_NAME,
        }
    except Exception as exc:
        logger.warning("Status check failed: %s", exc)
        return {
            "status": "offline",
            "provider": "ollama",
            "ollama_host": OLLAMA_HOST,
            "configured_model": MODEL_NAME,
            "embed_model": EMBED_MODEL,
            "llm_ready": False,
            "embed_ready": False,
            "auth_required": bool(API_KEY),
            "error": str(exc),
            "assistant_name": ASSISTANT_NAME,
            "total_documents": len(docs),
            "total_chunks": total_chunks,
        }


# ==============================================================================
# Document Management Endpoints (RAG Ingestion)
# ==============================================================================


@app.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    authenticated: bool = Depends(require_api_key),
) -> Dict[str, Any]:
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

    target_path = KNOWLEDGE_DIR / clean_filename
    size_bytes = 0
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024

    try:
        with target_path.open("wb") as buffer:
            while chunk := await file.read(1024 * 64):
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
        target_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Blade struck a knot while reading the scroll: {exc}",
        )


@app.get("/api/documents")
async def get_documents(authenticated: bool = Depends(require_api_key)) -> Dict[str, Any]:
    """Retrieve list of currently ingested documents in the knowledge base."""
    docs = vectorstore.list_documents()
    return {
        "documents": docs,
        "total_documents": len(docs),
        "total_chunks": vectorstore.collection.count(),
    }


@app.delete("/api/documents/{file_name}")
async def delete_document(
    file_name: str,
    authenticated: bool = Depends(require_api_key),
) -> Dict[str, Any]:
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
async def clear_all_documents(authenticated: bool = Depends(require_api_key)) -> Dict[str, Any]:
    """Wipe all documents and vector embeddings from the knowledge base."""
    vectorstore.clear_all()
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
# Real-Time WebSocket Streaming Endpoint with Authentication
# ==============================================================================


@app.websocket("/ws")
async def websocket_chat_endpoint(websocket: WebSocket) -> None:
    """Handle real-time WebSocket connection for streaming RAG chat replies with API key check."""
    await websocket.accept()

    # Validate API key if configured
    if API_KEY:
        query_key = websocket.query_params.get("api_key")
        header_key = websocket.headers.get("x-api-key")
        provided_key = (query_key or header_key or "").strip()

        if provided_key != API_KEY:
            logger.warning("WebSocket unauthorized: missing or invalid API key.")
            await websocket.send_json(
                {
                    "type": "error",
                    "code": "AUTH_REQUIRED",
                    "message": "Blade blocked: Valid API key is required to access Zoro's dojo.",
                }
            )
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

    logger.info("Crewmate connected to Zoro's dojo via WebSocket.")

    total_docs = len(vectorstore.list_documents())
    await websocket.send_json(
        {
            "type": "welcome",
            "assistant_name": ASSISTANT_NAME,
            "model_name": MODEL_NAME,
            "embed_model": EMBED_MODEL,
            "provider": LLM_PROVIDER,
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
                    token_gen, citations = await stream_rag_chat(
                        user_query=user_content,
                        history=formatted_history,
                        top_k=TOP_K,
                    )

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
                    logger.error("Connection error: %s", err)
                    err_msg = (
                        f"Can't reach the backend at {OLLAMA_HOST}. "
                        "Make sure your Ollama daemon is running (`ollama serve`) or configure GROQ_API_KEY."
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
