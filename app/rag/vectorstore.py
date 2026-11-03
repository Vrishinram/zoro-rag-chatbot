"""ChromaDB persistent vector store operations for Zoro RAG pipeline."""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import chromadb

from app.config import CHROMA_PATH, KNOWLEDGE_DIR, TOP_K
from app.rag.embedder import embedder

logger = logging.getLogger("zoro-vectorstore")

COLLECTION_NAME = "zoro_knowledge"


class ChromaVectorStore:
    """Manages persistent document embeddings and semantic retrieval with ChromaDB."""

    def __init__(self, persist_dir: Path = CHROMA_PATH):
        self.persist_dir = persist_dir
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"description": "Zoro Ship Logs & Intelligence Archives"},
        )

    def delete_document(self, file_name: str) -> int:
        """Remove all chunks associated with a specific file_name from ChromaDB and disk."""
        deleted_count = 0
        try:
            # Query existing chunks for this file
            existing = self.collection.get(where={"file_name": file_name})
            existing_ids = existing.get("ids", []) if existing else []

            if existing_ids:
                self.collection.delete(ids=existing_ids)
                deleted_count = len(existing_ids)
                logger.info("Deleted %d existing chunks for '%s'", deleted_count, file_name)

            # Clean up local file in knowledge directory if it exists
            local_file = KNOWLEDGE_DIR / file_name
            if local_file.exists():
                try:
                    local_file.unlink()
                except OSError as err:
                    logger.warning("Could not delete physical file %s: %s", local_file, err)

        except Exception as exc:
            logger.error("Failed to delete document '%s': %s", file_name, exc)

        return deleted_count

    def add_documents(self, chunks: List[Dict[str, Any]]) -> int:
        """Embed and store chunked documents. Replaces existing chunks if file was previously loaded."""
        if not chunks:
            return 0

        # Group by file_name to remove old duplicates first
        file_names = {c["metadata"]["file_name"] for c in chunks if "file_name" in c.get("metadata", {})}
        for f_name in file_names:
            self.delete_document(f_name)

        ids: List[str] = []
        documents: List[str] = []
        metadatas: List[Dict[str, Any]] = []

        for c in chunks:
            ids.append(c["chunk_id"])
            documents.append(c["text"])

            # Sanitize metadata for ChromaDB (must only contain str, int, float, bool)
            clean_meta = {}
            for k, v in c.get("metadata", {}).items():
                if isinstance(v, (str, int, float, bool)):
                    clean_meta[k] = v
                elif v is not None:
                    clean_meta[k] = str(v)
            metadatas.append(clean_meta)

        logger.info("Generating embeddings for %d chunks...", len(documents))
        embeddings = embedder.embed_documents(documents)

        # Batch insert into ChromaDB
        batch_size = 64
        for i in range(0, len(ids), batch_size):
            end_idx = i + batch_size
            self.collection.add(
                ids=ids[i:end_idx],
                documents=documents[i:end_idx],
                embeddings=embeddings[i:end_idx],
                metadatas=metadatas[i:end_idx],
            )

        logger.info("Successfully added %d chunks to collection '%s'", len(ids), COLLECTION_NAME)
        return len(ids)

    def search(self, query: str, top_k: int = TOP_K) -> List[Dict[str, Any]]:
        """Perform semantic similarity search against stored document chunks."""
        total_docs = self.collection.count()
        if total_docs == 0:
            return []

        query_embedding = embedder.embed_query(query)
        if not query_embedding:
            return []

        effective_k = min(top_k, total_docs)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=effective_k,
            include=["documents", "metadatas", "distances"],
        )

        matches: List[Dict[str, Any]] = []
        if not results or not results.get("documents"):
            return matches

        doc_list = results["documents"][0]
        meta_list = results["metadatas"][0] if results.get("metadatas") else [{}] * len(doc_list)
        dist_list = results["distances"][0] if results.get("distances") else [0.0] * len(doc_list)

        for text, meta, dist in zip(doc_list, meta_list, dist_list):
            matches.append(
                {
                    "text": text,
                    "metadata": meta,
                    "distance": dist,
                }
            )

        return matches

    def list_documents(self) -> List[Dict[str, Any]]:
        """List distinct uploaded files with chunk counts, types, and sizes."""
        total_count = self.collection.count()
        if total_count == 0:
            return []

        # Fetch all metadata from collection
        all_records = self.collection.get(include=["metadatas", "documents"])
        metas = all_records.get("metadatas", [])
        docs = all_records.get("documents", [])

        file_stats: Dict[str, Dict[str, Any]] = {}

        for meta, text in zip(metas, docs):
            file_name = meta.get("file_name", "unknown")
            source_type = meta.get("source_type", "unknown")

            if file_name not in file_stats:
                file_path = KNOWLEDGE_DIR / file_name
                file_size_bytes = file_path.stat().st_size if file_path.exists() else 0
                file_stats[file_name] = {
                    "file_name": file_name,
                    "source_type": source_type,
                    "chunk_count": 0,
                    "total_chars": 0,
                    "file_size_bytes": file_size_bytes,
                }

            file_stats[file_name]["chunk_count"] += 1
            file_stats[file_name]["total_chars"] += len(text)

        return list(file_stats.values())

    def clear_all(self) -> None:
        """Clear entire knowledge base collection."""
        self.client.delete_collection(COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"description": "Zoro Ship Logs & Intelligence Archives"},
        )
        logger.info("Cleared entire vectorstore collection.")


vectorstore = ChromaVectorStore()

