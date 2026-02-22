import os

from dotenv import load_dotenv
from pydantic import BaseModel


# Load backend/.env so local settings are honored.
load_dotenv()


class Settings(BaseModel):
    data_dir: str = os.getenv("DATA_DIR", "data")
    qdrant_path: str = os.getenv("QDRANT_PATH", "qdrant")
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama2")
    embed_model: str = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    drive_client_secret: str = os.getenv("DRIVE_CLIENT_SECRET", "config/client_secret.json")
    drive_token_path: str = os.getenv("DRIVE_TOKEN_PATH", "config/token.json")
    drive_shared_folder_id: str = os.getenv("DRIVE_SHARED_FOLDER_ID", "")


settings = Settings()
