from typing import List, Dict, Any

from ..db.vector import VectorStore


vector_store = VectorStore()


def _filter_upload(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [c for c in chunks if c.get("source") == "upload"]


def extract_text(query: str, limit: int = 10) -> List[Dict[str, Any]]:
    chunks = vector_store.search(query, limit=limit)
    chunks = _filter_upload(chunks)
    return [c for c in chunks if c.get("type") in ["text", "ocr"]]


def extract_tables(query: str, limit: int = 6) -> List[Dict[str, Any]]:
    chunks = vector_store.search(query, limit=limit)
    chunks = _filter_upload(chunks)
    return [c for c in chunks if c.get("type") == "table"]


def extract_figures(query: str, limit: int = 6) -> List[Dict[str, Any]]:
    chunks = vector_store.search(query, limit=limit)
    chunks = _filter_upload(chunks)
    return [c for c in chunks if c.get("type") == "ocr"]
