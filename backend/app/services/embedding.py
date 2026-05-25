"""
Embedding service using Ollama (nomic-embed-text) + ChromaDB.
No sentence_transformers / huggingface dependency needed.
"""

import uuid
import httpx
import chromadb
from app.config import settings


class EmbeddingService:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
        self.embed_model = settings.OLLAMA_EMBED_MODEL   # e.g. "nomic-embed-text"
        self.ollama_url  = settings.OLLAMA_BASE_URL

    def get_or_create_collection(self, meeting_id: str):
        name = f"meeting_{meeting_id.replace('-', '_')}"
        return self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"}
        )

    async def embed_text(self, text: str) -> list:
        """Call Ollama /api/embeddings to get a vector."""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    f"{self.ollama_url}/api/embeddings",
                    json={"model": self.embed_model, "prompt": text},
                )
                resp.raise_for_status()
                return resp.json()["embedding"]
        except Exception as e:
            print(f"Ollama embedding error: {e}")
            # Return a zero vector so ChromaDB doesn't crash
            return [0.0] * 768

    async def store_transcript(self, meeting_id: str, transcript_text: str,
                               speaker: str = "Unknown"):
        try:
            collection = self.get_or_create_collection(meeting_id)
            embedding  = await self.embed_text(transcript_text)
            doc_id     = str(uuid.uuid4())
            collection.add(
                ids=[doc_id],
                embeddings=[embedding],
                documents=[transcript_text],
                metadatas=[{"speaker": speaker, "meeting_id": meeting_id}],
            )
            return {"status": "stored", "doc_id": doc_id}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    async def search_similar(self, meeting_id: str, query: str,
                             n_results: int = 5) -> list:
        try:
            collection     = self.get_or_create_collection(meeting_id)
            query_embedding = await self.embed_text(query)
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
            )
            return results["documents"][0] if results["documents"] else []
        except Exception as e:
            print(f"Search error: {e}")
            return []

    async def get_all_transcripts(self, meeting_id: str) -> list:
        try:
            collection = self.get_or_create_collection(meeting_id)
            results    = collection.get()
            return results["documents"] if results["documents"] else []
        except Exception as e:
            print(f"Fetch error: {e}")
            return []


embedding_service = EmbeddingService()
