import json
from typing import List, Dict, Any, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from ..db.vector import VectorStore
from ..llm import OllamaClient


router = APIRouter(prefix="/chat", tags=["chat"])
vector_store = VectorStore()
llm = OllamaClient()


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
    chunks = vector_store.search(req.message, limit=6)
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
        "Return JSON with keys: answer (string), citations (array of chunk_id strings used)."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        *memory,
        {"role": "user", "content": "Context:\n" + "\n".join(context_lines)},
        {"role": "user", "content": req.message},
    ]

    raw = llm.chat(messages, format_json=True)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = {"answer": "Information not available in provided documents.", "citations": []}

    answer = data.get("answer", "Information not available in provided documents.")
    cited_ids = set(data.get("citations", []))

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
