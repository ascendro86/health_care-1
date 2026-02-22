import uuid
from typing import List, Dict, Any

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer

from ..config import settings
from ..storage import ensure_dir


COLLECTION_NAME = "documents"

# Global instance - initialized lazily on first use
_embedder = None
_client = None


class VectorStore:
    def __init__(self) -> None:
        self.client = self._get_client()
        self.embedder = self._get_embedder()
        self._ensure_collection()

    @staticmethod
    def _get_client() -> QdrantClient:
        global _client
        if _client is None:
            ensure_dir(settings.qdrant_path)
            _client = QdrantClient(path=settings.qdrant_path)
        return _client

    @staticmethod
    def _get_embedder() -> SentenceTransformer:
        global _embedder
        if _embedder is None:
            _embedder = SentenceTransformer(settings.embed_model)
        return _embedder

    def _ensure_collection(self) -> None:
        existing = [c.name for c in self.client.get_collections().collections]
        if COLLECTION_NAME in existing:
            return
        dim = self.embedder.get_sentence_embedding_dimension()
        self.client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )

    def embed(self, texts: List[str]) -> List[List[float]]:
        return self.embedder.encode(texts, normalize_embeddings=True).tolist()

    def upsert_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        if not chunks:
            return
        vectors = self.embed([c["text"] for c in chunks])
        points = []
        for chunk, vector in zip(chunks, vectors):
            point_id = str(uuid.uuid4())
            payload = dict(chunk)
            payload["chunk_id"] = payload.get("chunk_id", point_id)
            points.append(PointStruct(id=point_id, vector=vector, payload=payload))
        self.client.upsert(collection_name=COLLECTION_NAME, points=points)

    def search(self, query: str, limit: int = 6) -> List[Dict[str, Any]]:
        vector = self.embed([query])[0]
        results = self.client.search(collection_name=COLLECTION_NAME, query_vector=vector, limit=limit)
        return [r.payload for r in results]
