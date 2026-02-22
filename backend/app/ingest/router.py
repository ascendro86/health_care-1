import os
import uuid
import io
from typing import List

from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel

from ..db.vector import VectorStore
from ..storage import save_upload, ensure_dir
from .parse import parse_file
from .drive import list_shared_folder_files, download_file
from ..config import settings


router = APIRouter(prefix="/ingest", tags=["ingest"])
_vector_store = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store


class IngestResponse(BaseModel):
    ingested: int


@router.post("/upload", response_model=IngestResponse)
async def ingest_upload(files: List[UploadFile] = File(...)) -> IngestResponse:
    vector_store = get_vector_store()
    total = 0
    for f in files:
        content = await f.read()
        path = save_upload(io.BytesIO(content), f.filename)
        doc_id = str(uuid.uuid4())
        chunks = parse_file(path, doc_id, f.filename, "upload", None)
        vector_store.upsert_chunks(chunks)
        total += 1
    return IngestResponse(ingested=total)


@router.post("/drive", response_model=IngestResponse)
def ingest_drive() -> IngestResponse:
    vector_store = get_vector_store()
    if not settings.drive_shared_folder_id:
        return IngestResponse(ingested=0)
    files = list_shared_folder_files(settings.drive_shared_folder_id)
    drive_dir = ensure_dir(os.path.join(settings.data_dir, "drive"))
    total = 0
    for f in files:
        file_id = f.get("id")
        name = f.get("name")
        if not file_id or not name:
            continue
        dest = os.path.join(drive_dir, name)
        download_file(file_id, dest)
        doc_id = str(uuid.uuid4())
        chunks = parse_file(dest, doc_id, name, "drive", file_id)
        vector_store.upsert_chunks(chunks)
        total += 1
    return IngestResponse(ingested=total)
