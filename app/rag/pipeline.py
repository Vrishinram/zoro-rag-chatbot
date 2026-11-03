"""RAG Pipeline combining ingestion, retrieval, prompt crafting, and streaming for Zoro.
Supports local Ollama as well as cloud API keys (Groq / OpenAI) for users cloning from GitHub.
"""

import json
import logging
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Tuple

import httpx
import ollama

from app.config import (
    GROQ_API_KEY,
    LLM_PROVIDER,
    MODEL_NAME,
    OLLAMA_HOST,
    OPENAI_API_KEY,
    SYSTEM_PROMPT,
    TEMPERATURE,
    TOP_K,
)
from app.rag.chunker import chunk_documents
from app.rag.loader import load_document
from app.rag.vectorstore import vectorstore

logger = logging.getLogger("zoro-rag-pipeline")


def ingest_file(file_path: Path | str) -> Dict[str, Any]:
    """Load, chunk, and embed a source file into the persistent vector store."""
    path = Path(file_path)
    logger.info("Ingesting document: %s", path.name)

    raw_docs = load_document(path)
    if not raw_docs:
        return {"file_name": path.name, "chunks": 0, "status": "empty"}

    chunks = chunk_documents(raw_docs)
    added_count = vectorstore.add_documents(chunks)

    return {
        "file_name": path.name,
        "chunks": added_count,
        "source_type": raw_docs[0].get("metadata", {}).get("source_type", "document"),
        "status": "ingested",
    }


def format_citation(meta: Dict[str, Any]) -> str:
    """Format metadata into a clean source citation label."""
    file_name = meta.get("file_name", "Scroll")
    source_type = meta.get("source_type", "")

    if source_type == "pdf" and "page" in meta:
        return f"{file_name} (Page {meta['page']})"
    elif source_type in ("excel", "csv"):
        sheet = meta.get("sheet_name")
        row = meta.get("row")
        parts = [file_name]
        if sheet:
            parts.append(f"Sheet '{sheet}'")
        if row is not None:
            parts.append(f"Row {row}")
        return " - ".join(parts)
    return file_name


def build_rag_prompt_messages(
    user_query: str,
    history: List[Dict[str, str]],
    retrieved_chunks: List[Dict[str, Any]],
    total_docs_count: int,
) -> Tuple[List[Dict[str, str]], List[Dict[str, Any]]]:
    """Construct the prompt messages array including Zoro persona and retrieved document context."""
    citations: List[Dict[str, Any]] = []

    if total_docs_count > 0 and retrieved_chunks:
        context_parts: List[str] = []
        for idx, chunk in enumerate(retrieved_chunks):
            meta = chunk.get("metadata", {})
            text = chunk.get("text", "").strip()
            citation_label = format_citation(meta)
            citations.append({"label": citation_label, "metadata": meta})

            context_parts.append(
                f"--- [EXCERPT {idx + 1}: {citation_label}] ---\n{text}"
            )

        context_str = "\n\n".join(context_parts)

        rag_instruction = (
            f"{SYSTEM_PROMPT}\n\n"
            "=== SHIP LOGS & SCROLL INTELLIGENCE (RETRIEVED CONTEXT) ===\n"
            f"{context_str}\n"
            "=== INSTRUCTIONS FOR ZORO ===\n"
            "1. Answer the crewmate's query accurately using the intelligence from the scrolls above.\n"
            "2. Always reference or cite the source file, page, or sheet/row when providing specific details.\n"
            "3. If the answer is NOT present or verified in these scrolls, state so HONESTLY and plainly "
            "(e.g., 'That intelligence isn't written in the ship's logs/scrolls...'). Do NOT fabricate or make up details.\n"
            "4. Stay in character: calm, stoic, loyal crewmate, direct and sharp."
        )
    elif total_docs_count > 0 and not retrieved_chunks:
        rag_instruction = (
            f"{SYSTEM_PROMPT}\n\n"
            "Note: The crew has scrolls and documents stored, but no matching records were found for this query. "
            "Tell the crewmate honestly that nothing in the archives speaks of this, but keep your stance sharp."
        )
    else:
        rag_instruction = SYSTEM_PROMPT

    messages: List[Dict[str, str]] = [{"role": "system", "content": rag_instruction}]

    for h in history:
        role = h.get("role")
        content = h.get("content", "")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_query})
    return messages, citations


async def stream_rag_chat(
    user_query: str,
    history: List[Dict[str, str]],
    top_k: int = TOP_K,
) -> Tuple[AsyncGenerator[str, None], List[Dict[str, Any]]]:
    """Retrieve relevant chunks and stream Zoro's RAG response via local Ollama or Cloud API key."""
    total_docs = vectorstore.collection.count()
    retrieved_chunks: List[Dict[str, Any]] = []

    if total_docs > 0:
        retrieved_chunks = vectorstore.search(user_query, top_k=top_k)

    messages, citations = build_rag_prompt_messages(
        user_query, history, retrieved_chunks, total_docs
    )

    # 1. Cloud Groq Provider (Fast Llama 3.2 via API key)
    if LLM_PROVIDER == "groq" and GROQ_API_KEY:
        groq_model = "llama-3.2-3b-preview" if MODEL_NAME == "llama3.2" else MODEL_NAME

        async def groq_token_generator() -> AsyncGenerator[str, None]:
            async with httpx.AsyncClient(timeout=60.0) as http_client:
                async with http_client.stream(
                    "POST",
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": groq_model,
                        "messages": messages,
                        "temperature": TEMPERATURE,
                        "stream": True,
                    },
                ) as response:
                    if response.status_code != 200:
                        err_body = await response.aread()
                        raise RuntimeError(
                            f"Groq API error ({response.status_code}): {err_body.decode('utf-8', errors='ignore')}"
                        )
                    async for line in response.aiter_lines():
                        line = line.strip()
                        if not line or not line.startswith("data: "):
                            continue
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            pass

        return groq_token_generator(), citations

    # 2. Cloud OpenAI Provider
    elif LLM_PROVIDER == "openai" and OPENAI_API_KEY:
        openai_model = "gpt-4o-mini"

        async def openai_token_generator() -> AsyncGenerator[str, None]:
            async with httpx.AsyncClient(timeout=60.0) as http_client:
                async with http_client.stream(
                    "POST",
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {OPENAI_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": openai_model,
                        "messages": messages,
                        "temperature": TEMPERATURE,
                        "stream": True,
                    },
                ) as response:
                    if response.status_code != 200:
                        err_body = await response.aread()
                        raise RuntimeError(
                            f"OpenAI error ({response.status_code}): {err_body.decode('utf-8', errors='ignore')}"
                        )
                    async for line in response.aiter_lines():
                        line = line.strip()
                        if not line or not line.startswith("data: "):
                            continue
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            pass

        return openai_token_generator(), citations

    # 3. Default: Local Ollama Provider
    else:
        client = ollama.AsyncClient(host=OLLAMA_HOST)

        async def ollama_token_generator() -> AsyncGenerator[str, None]:
            stream = await client.chat(
                model=MODEL_NAME,
                messages=messages,
                options={"temperature": TEMPERATURE},
                stream=True,
            )
            async for chunk in stream:
                token = ""
                if hasattr(chunk, "message") and hasattr(chunk.message, "content"):
                    token = chunk.message.content or ""
                elif isinstance(chunk, dict) and "message" in chunk:
                    token = chunk["message"].get("content", "")

                if token:
                    yield token

        return ollama_token_generator(), citations
