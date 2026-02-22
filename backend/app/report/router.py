# import json
# import os
# from typing import List, Dict, Any

# from fastapi import APIRouter
# from pydantic import BaseModel

# from ..llm import OllamaClient
# from ..config import settings
# from ..storage import ensure_dir
# from .tools import extract_text, extract_tables, extract_figures
# from .pdf import export_report_pdf


# router = APIRouter(prefix="/report", tags=["report"])
# llm = OllamaClient()


# class ReportRequest(BaseModel):
#     session_id: str
#     sections: List[str]


# class ReportResponse(BaseModel):
#     report_id: str
#     download_url: str


# @router.post("", response_model=ReportResponse)
# def create_report(req: ReportRequest) -> ReportResponse:
#     calls = []
#     for section in req.sections:
#         tool = "extract_text"
#         if "table" in section.lower():
#             tool = "extract_tables"
#         if "graph" in section.lower() or "figure" in section.lower() or "chart" in section.lower():
#             tool = "extract_figures"
#         calls.append({"section": section, "tool": tool, "query": section})

#     report_sections: Dict[str, List[str]] = {}

#     for call in calls:
#         section = call.get("section")
#         tool = call.get("tool")
#         query = call.get("query", section)
#         if not section:
#             continue
#         if tool == "extract_tables":
#             chunks = extract_tables(query)
#         elif tool == "extract_figures":
#             chunks = extract_figures(query)
#         else:
#             chunks = extract_text(query)
#         report_sections.setdefault(section, [])
#         for c in chunks:
#             report_sections[section].append(c.get("raw_text") or c.get("text", ""))

#         if "summary" in section.lower():
#             combined = "\n".join(report_sections[section]).strip()
#             if combined:
#                 summary = llm.chat(
#                     [
#                         {"role": "system", "content": "Summarize the content concisely. Return plain text."},
#                         {"role": "user", "content": combined},
#                     ],
#                     format_json=False,
#                 )
#                 report_sections[section].append("Summary: " + summary.strip())

#     report_id = req.session_id
#     out_dir = ensure_dir(os.path.join(settings.data_dir, "reports"))
#     pdf_path = f"{out_dir}/{report_id}.pdf"
#     export_report_pdf(report_sections, pdf_path)

#     return ReportResponse(report_id=report_id, download_url=f"/report/{report_id}/download")





import json
import os
from typing import List, Dict
from fastapi import APIRouter
from pydantic import BaseModel
from ..llm import OllamaClient
from ..config import settings
from ..storage import ensure_dir
from .pdf import export_report_pdf

router = APIRouter(prefix="/report", tags=["report"])
DEMO_ENV_VAR = "REPORT_DEMO"

_llm = None


def get_llm() -> OllamaClient:
    global _llm
    if _llm is None:
        _llm = OllamaClient()
    return _llm


class ReportRequest(BaseModel):
    session_id: str
    sections: List[str]

@router.post("")
def create_report(req: ReportRequest):
    llm = get_llm()
    
    if os.getenv(DEMO_ENV_VAR, "0") == "1":
        report_content = {}
        for section in req.sections:
            report_content[section] = [
                f"{section} (demo)",
                "Placeholder content generated for UI testing.",
            ]
        out_path = os.path.join(settings.data_dir, "reports", f"{req.session_id}.pdf")
        export_report_pdf(report_content, out_path)
        return {"report_id": req.session_id, "download_url": f"/report/{req.session_id}/download"}

    # Step 1: Use LLM to decide which tool to call for each section (Function Calling)
    from .tools import extract_text, extract_tables, extract_figures

    planner_prompt = (
        f"For these report sections: {req.sections}, choose the best tool for each: "
        "'extract_text', 'extract_tables', or 'extract_figures'. "
        "Return ONLY a JSON list: [{\"section\": \"name\", \"tool\": \"tool_name\"}]"
    )
    plan_raw = llm.chat([{"role": "user", "content": planner_prompt}], format_json=True)
    plan = json.loads(plan_raw)

    report_content = {}
    for item in plan:
        section, tool = item['section'], item['tool']
        
        # Step 2: Trigger the tool
        if tool == "extract_tables": chunks = extract_tables(section)
        elif tool == "extract_figures": chunks = extract_figures(section)
        else: chunks = extract_text(section)
        
        # Step 3: Preserve exact data (Requirement 28)
        content_list = [c.get("raw_text", "") for c in chunks]
        
        # Handle Summary (Requirement 29)
        if "summary" in section.lower():
            summary = llm.chat([{"role": "user", "content": f"Summarize this: {' '.join(content_list)}"}])
            content_list.append(f"\nSummary: {summary}")
            
        report_content[section] = content_list

    out_path = os.path.join(settings.data_dir, "reports", f"{req.session_id}.pdf")
    export_report_pdf(report_content, out_path)
    return {"report_id": req.session_id, "download_url": f"/report/{req.session_id}/download"}
