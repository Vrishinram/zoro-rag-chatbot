"""Text chunking with overlap and metadata preservation for Zoro RAG pipeline."""

from typing import Any, Dict, List
from app.config import CHUNK_OVERLAP, CHUNK_SIZE


def split_text_with_overlap(
    text: str, chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP
) -> List[str]:
    """Split text into overlapping chunks, attempting to break on natural boundaries."""
    text = text.strip()
    if not text:
        return []

    if len(text) <= chunk_size:
        return [text]

    chunks: List[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        # If not at the very end of text, find a natural break point (paragraph, newline, period, space)
        if end < text_len:
            lookback_limit = max(start + chunk_overlap, end - 120)
            best_break = -1

            # Priority 1: double newline (paragraph)
            p_break = text.rfind("\n\n", lookback_limit, end)
            if p_break != -1:
                best_break = p_break + 2

            # Priority 2: single newline
            if best_break == -1:
                n_break = text.rfind("\n", lookback_limit, end)
                if n_break != -1:
                    best_break = n_break + 1

            # Priority 3: period followed by space
            if best_break == -1:
                dot_break = text.rfind(". ", lookback_limit, end)
                if dot_break != -1:
                    best_break = dot_break + 2

            # Priority 4: space
            if best_break == -1:
                space_break = text.rfind(" ", lookback_limit, end)
                if space_break != -1:
                    best_break = space_break + 1

            if best_break != -1:
                end = best_break

        chunk_content = text[start:end].strip()
        if chunk_content:
            chunks.append(chunk_content)

        # Move forward, maintaining overlap
        if end >= text_len:
            break
        start = max(start + 1, end - chunk_overlap)

    return chunks


def chunk_documents(
    documents: List[Dict[str, Any]],
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> List[Dict[str, Any]]:
    """Convert raw documents into chunked units with metadata and unique chunk IDs."""
    all_chunks: List[Dict[str, Any]] = []
    chunk_counter: Dict[str, int] = {}

    for doc in documents:
        raw_text = doc.get("text", "")
        base_meta = doc.get("metadata", {}).copy()
        file_name = base_meta.get("file_name", "unknown")

        if file_name not in chunk_counter:
            chunk_counter[file_name] = 0

        sub_chunks = split_text_with_overlap(raw_text, chunk_size, chunk_overlap)

        for chunk_text in sub_chunks:
            chunk_idx = chunk_counter[file_name]
            chunk_counter[file_name] += 1

            # Create clean chunk ID
            chunk_id = f"{file_name}_chunk_{chunk_idx}"

            chunk_meta = base_meta.copy()
            chunk_meta["chunk_id"] = chunk_id
            chunk_meta["chunk_index"] = chunk_idx

            all_chunks.append(
                {
                    "chunk_id": chunk_id,
                    "text": chunk_text,
                    "metadata": chunk_meta,
                }
            )

    return all_chunks

