"""
Configuration module — loads environment variables and exposes app settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Mistral AI ───────────────────────────────────────────────────────────────
MISTRAL_API_KEY: str = os.getenv("MISTRAL_API_KEY", "")
MISTRAL_MODEL: str = os.getenv("MISTRAL_MODEL", "mistral-small-latest")
MISTRAL_EMBED_MODEL: str = os.getenv("MISTRAL_EMBED_MODEL", "mistral-embed")

# ── Backend ──────────────────────────────────────────────────────────────────
BACKEND_HOST: str = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000"))
BACKEND_URL: str = f"http://{BACKEND_HOST}:{BACKEND_PORT}"

# ── Directories ──────────────────────────────────────────────────────────────
BASE_DIR: Path = Path(__file__).resolve().parent
UPLOAD_DIR: Path = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
CHROMA_PERSIST_DIR: Path = BASE_DIR / os.getenv("CHROMA_PERSIST_DIR", "chroma_db")
NOTES_DIR: Path = BASE_DIR / "generated_notes"

# Ensure directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)
NOTES_DIR.mkdir(parents=True, exist_ok=True)

# ── Whisper / ASR ────────────────────────────────────────────────────────────
WHISPER_MODEL_SIZE: str = os.getenv("WHISPER_MODEL_SIZE", "base")
WHISPER_DEVICE: str = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE: str = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

# ── Pipeline ─────────────────────────────────────────────────────────────────
CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))          # tokens per chunk
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "50"))     # overlap tokens
RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "5"))              # retrieval top-k

# ── Supported formats ────────────────────────────────────────────────────────
SUPPORTED_EXTENSIONS: set[str] = {".wav", ".mp3", ".mp4", ".ogg", ".m4a"}
