import os
from pathlib import Path
from typing import BinaryIO

from .config import settings


def ensure_dir(path: str) -> str:
    if path == ":memory:":
        return path
    Path(path).mkdir(parents=True, exist_ok=True)
    return path


def get_docs_dir() -> str:
    return ensure_dir(os.path.join(settings.data_dir, "docs"))


def get_chunks_dir() -> str:
    return ensure_dir(os.path.join(settings.data_dir, "chunks"))


def save_upload(file_obj: BinaryIO, filename: str) -> str:
    docs_dir = get_docs_dir()
    safe_name = filename.replace("..", "_")
    path = os.path.join(docs_dir, safe_name)
    with open(path, "wb") as f:
        f.write(file_obj.read())
    return path
