"""
FastAPI server entry point for the Lecture Assistant backend.

Run directly:
    python main.py

The server will start on the port specified in .env (default: 8000).
"""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import router
import config


app = FastAPI(
    title="Lecture Assistant API",
    description="End-to-end lecture intelligence platform — transcription, notes, Q&A, and export.",
    version="1.0.0",
)

# ── CORS (allow Streamlit frontend) ──────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mount routes ─────────────────────────────────────────────────────────────
app.include_router(router)


if __name__ == "__main__":
    print(f"🚀 Starting Lecture Assistant backend on {config.BACKEND_HOST}:{config.BACKEND_PORT}")
    uvicorn.run(
        "main:app",
        host=config.BACKEND_HOST,
        port=config.BACKEND_PORT,
        reload=False,
        log_level="info",
    )
