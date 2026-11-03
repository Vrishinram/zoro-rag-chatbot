"""Embeddings generator using Ollama nomic-embed-text for Zoro RAG pipeline."""

import logging
from typing import List
import ollama

from app.config import EMBED_MODEL, OLLAMA_HOST

logger = logging.getLogger("zoro-embedder")


class OllamaEmbedder:
    """Interface for generating vector embeddings through Ollama nomic-embed-text."""

    def __init__(self, host: str = OLLAMA_HOST, model: str = EMBED_MODEL):
        self.host = host
        self.model = model
        self.sync_client = ollama.Client(host=self.host)
        self.async_client = ollama.AsyncClient(host=self.host)

    def embed_query(self, text: str) -> List[float]:
        """Generate embedding vector for a single query text."""
        clean_text = text.strip()
        if not clean_text:
            return []

        try:
            # Use client.embed if available, otherwise fallback to embeddings
            if hasattr(self.sync_client, "embed"):
                resp = self.sync_client.embed(model=self.model, input=clean_text)
                if hasattr(resp, "embeddings") and resp.embeddings:
                    return resp.embeddings[0]
                elif isinstance(resp, dict) and "embeddings" in resp:
                    return resp["embeddings"][0]

            resp = self.sync_client.embeddings(model=self.model, prompt=clean_text)
            if hasattr(resp, "embedding"):
                return resp.embedding
            return resp.get("embedding", [])
        except Exception as exc:
            logger.error("Failed to generate embedding for query: %s", exc)
            raise

    async def aembed_query(self, text: str) -> List[float]:
        """Asynchronously generate embedding vector for a query text."""
        clean_text = text.strip()
        if not clean_text:
            return []

        try:
            if hasattr(self.async_client, "embed"):
                resp = await self.async_client.embed(model=self.model, input=clean_text)
                if hasattr(resp, "embeddings") and resp.embeddings:
                    return resp.embeddings[0]
                elif isinstance(resp, dict) and "embeddings" in resp:
                    return resp["embeddings"][0]

            resp = await self.async_client.embeddings(model=self.model, prompt=clean_text)
            if hasattr(resp, "embedding"):
                return resp.embedding
            return resp.get("embedding", [])
        except Exception as exc:
            logger.error("Failed to asynchronously generate embedding for query: %s", exc)
            raise

    def embed_documents(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """Generate embedding vectors for a list of document chunk texts in batches."""
        if not texts:
            return []

        all_embeddings: List[List[float]] = []

        for i in range(0, len(texts), batch_size):
            batch = [t.strip() for t in texts[i : i + batch_size]]
            try:
                if hasattr(self.sync_client, "embed"):
                    resp = self.sync_client.embed(model=self.model, input=batch)
                    embeddings = resp.embeddings if hasattr(resp, "embeddings") else resp.get("embeddings", [])
                    all_embeddings.extend(embeddings)
                else:
                    for single_text in batch:
                        resp = self.sync_client.embeddings(model=self.model, prompt=single_text)
                        emb = resp.embedding if hasattr(resp, "embedding") else resp.get("embedding", [])
                        all_embeddings.append(emb)
            except Exception as exc:
                logger.error("Error embedding batch of size %d: %s", len(batch), exc)
                # Fallback to one-by-one in this batch
                for single_text in batch:
                    try:
                        resp = self.sync_client.embeddings(model=self.model, prompt=single_text)
                        emb = resp.embedding if hasattr(resp, "embedding") else resp.get("embedding", [])
                        all_embeddings.append(emb)
                    except Exception as inner_exc:
                        logger.error("Failed to embed individual chunk: %s", inner_exc)
                        raise

        return all_embeddings


embedder = OllamaEmbedder()

