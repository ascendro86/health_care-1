# Medical Document Assistant (Local)

## Prereqs
- Python 3.10+
- Ollama running locally
- Tesseract OCR installed and in PATH

## Setup
1) Create a virtualenv and install deps:
```
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

2) Configure env:
```
copy .env.example .env
```

3) Google Drive OAuth (Desktop app):
- Create an OAuth client in Google Cloud Console (Desktop app)
- Download `client_secret.json` to `backend/config/client_secret.json`
- Set `DRIVE_SHARED_FOLDER_ID` in `.env` (the shared folder ID)

4) Start Ollama and pull models:
```
ollama pull llama3
```

5) Run API:
```
uvicorn app.main:app --reload --app-dir backend
```

Then open http://localhost:8000

## Notes
- Drive sync uses OAuth and will open a browser on first run when calling /ingest/drive.
- Reports are generated from uploaded docs only, per the task requirement.
