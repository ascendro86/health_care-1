import json
from typing import List, Dict, Any

from fastapi import APIRouter
from pydantic import BaseModel

from ..llm import OllamaClient
from ..storage import ensure_dir
from .tools import extract_text, extract_tables, extract_figures
from .pdf import export_report_pdf


router = APIRouter(prefix="/report", tags=["report"])
llm = OllamaClient()


class ReportRequest(BaseModel):
    session_id: str
    sections: List[str]


class ReportResponse(BaseModel):
    report_id: str
    download_url: str


def _plan_tools(sections: List[str]) -> List[Dict[str, Any]]:
    system_prompt = (
        "You are planning tool calls for a medical report. "
        "Given section names, choose tools to extract exact content from documents. "
        "Tools: extract_text, extract_tables, extract_figures. "
        "Return JSON: {calls:[{section, tool, query}], summaries:[section]} "
        "If a section is a summary, put it in summaries and still add extract_text call."
    )
    user_prompt = "Sections: " + ", ".join(sections)
    raw = llm.chat([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ], format_json=True)
    try:
        return json.loads(raw).get("calls", [])
    except json.JSONDecodeError:
        return []


@router.post("", response_model=ReportResponse)
def create_report(req: ReportRequest) -> ReportResponse:
    calls = _plan_tools(req.sections)
    if not calls:
        calls = []
        for section in req.sections:
            tool = "extract_text"
            if "table" in section.lower():
                tool = "extract_tables"
            if "graph" in section.lower() or "figure" in section.lower():
                tool = "extract_figures"
            calls.append({"section": section, "tool": tool, "query": section})

    report_sections: Dict[str, List[str]] = {}

    for call in calls:
        section = call.get("section")
        tool = call.get("tool")
        query = call.get("query", section)
        if not section:
            continue
        if tool == "extract_tables":
            chunks = extract_tables(query)
        elif tool == "extract_figures":
            chunks = extract_figures(query)
        else:
            chunks = extract_text(query)
        report_sections.setdefault(section, [])
        for c in chunks:
            report_sections[section].append(c.get("raw_text") or c.get("text", ""))

        if "summary" in section.lower():
            combined = "\n".join(report_sections[section]).strip()
            if combined:
                summary = llm.chat(
                    [
                        {"role": "system", "content": "Summarize the content concisely. Return plain text."},
                        {"role": "user", "content": combined},
                    ],
                    format_json=False,
                )
                report_sections[section].append("Summary: " + summary.strip())

    report_id = req.session_id
    out_dir = ensure_dir("data/reports")
    pdf_path = f"{out_dir}/{report_id}.pdf"
    export_report_pdf(report_sections, pdf_path)

    return ReportResponse(report_id=report_id, download_url=f"/report/{report_id}/download")
