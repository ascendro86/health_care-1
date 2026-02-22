import os
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .ingest.router import router as ingest_router
from .qa.router import router as chat_router
from .report.router import router as report_router


app = FastAPI(title="Medical Document Assistant")

app.include_router(ingest_router)
app.include_router(chat_router)
app.include_router(report_router)

static_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")


@app.get("/report/{report_id}/download")
def download_report(report_id: str):
    path = os.path.join("data", "reports", f"{report_id}.pdf")
    if not os.path.exists(path):
        return {"error": "Report not found"}
    return FileResponse(path, media_type="application/pdf", filename=f"{report_id}.pdf")
