import httpx
from typing import List, Dict, Any

from .config import settings


class OllamaClient:
    def __init__(self) -> None:
        self.base_url = settings.ollama_host.rstrip("/")
        self.model = settings.ollama_model

    def chat(self, messages: List[Dict[str, str]], format_json: bool = False) -> str:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }
        if format_json:
            payload["format"] = "json"
        with httpx.Client(timeout=120) as client:
            resp = client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["message"]["content"]
