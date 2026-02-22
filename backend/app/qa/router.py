import json
from typing import List, Dict, Any, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from ..db.vector import VectorStore
from ..llm import OllamaClient


router = APIRouter(prefix="/chat", tags=["chat"])
_vector_store = None
_llm = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store


def get_llm() -> OllamaClient:
    global _llm
    if _llm is None:
        _llm = OllamaClient()
    return _llm


class ChatRequest(BaseModel):
    session_id: str
    message: str


class Citation(BaseModel):
    doc_name: str
    chunk_id: str
    source: str
    drive_file_id: Optional[str] = None
    drive_link: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    citations: List[Citation]


SESSION_MEMORY: Dict[str, List[Dict[str, str]]] = {}


def _drive_link(file_id: Optional[str]) -> Optional[str]:
    if not file_id:
        return None
    return f"https://drive.google.com/file/d/{file_id}/view"


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    vector_store = get_vector_store()
    llm = get_llm()
    
    chunks = vector_store.search(req.message, limit=10)
    if not chunks:
        return ChatResponse(answer="Information not available in provided documents.", citations=[])

    context_lines = []
    for c in chunks:
        context_lines.append(
            f"[chunk_id={c.get('chunk_id')}] doc={c.get('doc_name')} page={c.get('page')} type={c.get('type')} text={c.get('text')}"
        )

    memory = SESSION_MEMORY.get(req.session_id, [])

    system_prompt = (
        "You are a clinical document assistant. Answer ONLY using the provided context. "
        "If the answer is not in context, respond exactly with: Information not available in provided documents. "
        "At the end of your answer, list the citations as: Citations: chunk_id1, chunk_id2, ..."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        *memory,
        {"role": "user", "content": "Context:\n" + "\n".join(context_lines)},
        {"role": "user", "content": req.message},
    ]

    raw = llm.chat(messages, format_json=False)
    # Parse answer and citations from text
    if "Citations:" in raw:
        parts = raw.split("Citations:", 1)
        answer = parts[0].strip()
        citations_part = parts[1].strip()
        cited_ids = set(c.strip() for c in citations_part.split(",") if c.strip())
    else:
        answer = raw.strip()
        cited_ids = set()

    citations: List[Citation] = []
    for c in chunks:
        if c.get("chunk_id") in cited_ids:
            citations.append(
                Citation(
                    doc_name=c.get("doc_name"),
                    chunk_id=c.get("chunk_id"),
                    source=c.get("source"),
                    drive_file_id=c.get("drive_file_id"),
                    drive_link=_drive_link(c.get("drive_file_id")),
                )
            )

    SESSION_MEMORY.setdefault(req.session_id, [])
    SESSION_MEMORY[req.session_id].append({"role": "user", "content": req.message})
    SESSION_MEMORY[req.session_id].append({"role": "assistant", "content": answer})

    return ChatResponse(answer=answer, citations=citations)
