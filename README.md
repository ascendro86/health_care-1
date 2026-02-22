# Medical Document Assistant (Local)

## Structure
- `backend/`: FastAPI API, ingestion, QA, report generation.
- `frontend/`: Static UI (served by the backend).
- `data/`: Local storage (Qdrant, uploads, reports).

## Prereqs
- Python 3.10+
- Ollama running locally
- Tesseract OCR installed and in PATH

## Setup
1) Create a virtualenv and install deps:
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r backend\requirements.txt
```

2) Configure env:
```powershell
copy backend\.env.example backend\.env
```

3) Google Drive OAuth (Desktop app):
- Create an OAuth client in Google Cloud Console (Desktop app).
- Download `client_secret.json` to `backend/config/client_secret.json`.
- Set `DRIVE_SHARED_FOLDER_ID` in `backend/.env` (the shared folder ID).

4) Start Ollama and pull models:
```powershell
ollama pull llama3
```

5) Run API (serves the frontend too):
```powershell
uvicorn app.main:app --reload --app-dir backend
```

Then open http://localhost:8000

## Notes
- Drive sync uses OAuth and will open a browser on first run when calling `/ingest/drive`.
- Reports are generated from uploaded docs only.
