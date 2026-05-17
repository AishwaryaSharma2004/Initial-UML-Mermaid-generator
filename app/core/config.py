from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "uml_app.db"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "llama-3.1-8b-instant"

def resolve_api_key(explicit_api_key: str | None = None) -> str:
    api_key = (explicit_api_key or os.getenv("GROQ_API_KEY", "")).strip()
    if not api_key or api_key == "PASTE_YOUR_GROQ_API_KEY_HERE":
        raise SystemExit("Set GROQ_API_KEY in the environment before generating diagrams.")
    return api_key


def resolve_model(explicit_model: str | None = None) -> str:
    return (explicit_model or os.getenv("GROQ_MODEL", DEFAULT_MODEL)).strip()

