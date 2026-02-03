import os
from typing import List, Dict, Any

import pdfplumber
from docx import Document
from openpyxl import load_workbook
from PIL import Image
import pytesseract


def _split_text(text: str, max_len: int = 800, overlap: int = 100) -> List[str]:
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_len)
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


def _normalize(text: str) -> str:
    return " ".join(text.split())


def parse_pdf(path: str, doc_id: str, doc_name: str, source: str, drive_file_id: str | None) -> List[Dict[str, Any]]:
    chunks: List[Dict[str, Any]] = []
    with pdfplumber.open(path) as pdf:
        for page_idx, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            for idx, piece in enumerate(_split_text(text)):
                chunks.append({
                    "doc_id": doc_id,
                    "doc_name": doc_name,
                    "source": source,
                    "drive_file_id": drive_file_id,
                    "page": page_idx,
                    "type": "text",
                    "text": _normalize(piece),
                    "raw_text": piece,
                    "chunk_id": f"{doc_id}:p{page_idx}:t{idx}",
                })
            tables = page.extract_tables() or []
            for t_idx, table in enumerate(tables):
                table_text = "\n".join(["\t".join([c or "" for c in row]) for row in table])
                if table_text.strip():
                    chunks.append({
                        "doc_id": doc_id,
                        "doc_name": doc_name,
                        "source": source,
                        "drive_file_id": drive_file_id,
                        "page": page_idx,
                        "type": "table",
                        "text": _normalize(table_text),
                        "raw_text": table_text,
                        "chunk_id": f"{doc_id}:p{page_idx}:tbl{t_idx}",
                    })
    return chunks


def parse_docx(path: str, doc_id: str, doc_name: str, source: str, drive_file_id: str | None) -> List[Dict[str, Any]]:
    doc = Document(path)
    full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    chunks: List[Dict[str, Any]] = []
    for idx, piece in enumerate(_split_text(full_text)):
        chunks.append({
            "doc_id": doc_id,
            "doc_name": doc_name,
            "source": source,
            "drive_file_id": drive_file_id,
            "page": None,
            "type": "text",
            "text": _normalize(piece),
            "raw_text": piece,
            "chunk_id": f"{doc_id}:t{idx}",
        })
    return chunks


def parse_xlsx(path: str, doc_id: str, doc_name: str, source: str, drive_file_id: str | None) -> List[Dict[str, Any]]:
    wb = load_workbook(path, data_only=True)
    chunks: List[Dict[str, Any]] = []
    for sheet in wb.worksheets:
        rows = []
        for row in sheet.iter_rows(values_only=True):
            rows.append("\t".join(["" if v is None else str(v) for v in row]))
        if rows:
            text = "\n".join(rows)
            for idx, piece in enumerate(_split_text(text)):
                chunks.append({
                    "doc_id": doc_id,
                    "doc_name": doc_name,
                    "source": source,
                    "drive_file_id": drive_file_id,
                    "page": sheet.title,
                    "type": "table",
                    "text": _normalize(piece),
                    "raw_text": piece,
                    "chunk_id": f"{doc_id}:{sheet.title}:t{idx}",
                })
    return chunks


def parse_image(path: str, doc_id: str, doc_name: str, source: str, drive_file_id: str | None) -> List[Dict[str, Any]]:
    image = Image.open(path)
    text = pytesseract.image_to_string(image)
    chunks: List[Dict[str, Any]] = []
    for idx, piece in enumerate(_split_text(text)):
        chunks.append({
            "doc_id": doc_id,
            "doc_name": doc_name,
            "source": source,
            "drive_file_id": drive_file_id,
            "page": None,
            "type": "ocr",
            "text": _normalize(piece),
            "raw_text": piece,
            "chunk_id": f"{doc_id}:img{idx}",
        })
    return chunks


def parse_file(path: str, doc_id: str, doc_name: str, source: str, drive_file_id: str | None) -> List[Dict[str, Any]]:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return parse_pdf(path, doc_id, doc_name, source, drive_file_id)
    if ext in [".docx", ".doc"]:
        return parse_docx(path, doc_id, doc_name, source, drive_file_id)
    if ext in [".xlsx", ".xls"]:
        return parse_xlsx(path, doc_id, doc_name, source, drive_file_id)
    if ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
        return parse_image(path, doc_id, doc_name, source, drive_file_id)
    return []
