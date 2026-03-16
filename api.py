"""
FastAPI route handlers for the Lecture Assistant backend.
"""

from __future__ import annotations

import uuid
import shutil
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import config
from pipeline import run_pipeline
from rag import build_vector_store, query_lecture, delete_vector_store
from docx_export import generate_docx


# ═══════════════════════════════════════════════════════════════════════════════
#  In-memory session store
# ═══════════════════════════════════════════════════════════════════════════════

class SessionData:
    def __init__(self, lecture_id: str, filename: str, notes: dict[str, Any]):
        self.lecture_id = lecture_id
        self.filename = filename
        self.notes = notes
        self.created_at = time.time()
        self.chunks: list[str] = []


sessions: dict[str, SessionData] = {}

router = APIRouter()


# ═══════════════════════════════════════════════════════════════════════════════
#  Request / Response models
# ═══════════════════════════════════════════════════════════════════════════════

class ChatRequest(BaseModel):
    lecture_id: str
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]


class SessionInfo(BaseModel):
    lecture_id: str
    filename: str
    title: str
    topic_count: int
    created_at: float


# ═══════════════════════════════════════════════════════════════════════════════
#  Endpoints
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@router.post("/process-lecture")
async def process_lecture(file: UploadFile = File(...)):
    """
    Upload an audio/video file, run the LangGraph pipeline,
    build vector store, and return structured notes.
    """
    # Validate file extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in config.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Supported: {', '.join(config.SUPPORTED_EXTENSIONS)}"
        )

    # Save uploaded file
    lecture_id = str(uuid.uuid4())[:8]
    upload_path = config.UPLOAD_DIR / f"{lecture_id}{ext}"

    try:
        with open(upload_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save upload: {e}")

    # Run pipeline
    try:
        notes = run_pipeline(str(upload_path))
    except RuntimeError as e:
        # Clean up uploaded file on pipeline error
        upload_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        upload_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}")

    # Store session
    session = SessionData(
        lecture_id=lecture_id,
        filename=file.filename or "unknown",
        notes=notes,
    )

    # Build vector store from transcript chunks
    transcript = notes.get("full_transcript", "")
    words = transcript.split()
    chunk_size = config.CHUNK_SIZE
    overlap = config.CHUNK_OVERLAP
    chunks = []
    i = 0
    while i < len(words):
        chunks.append(" ".join(words[i: i + chunk_size]))
        i += chunk_size - overlap
    if not chunks:
        chunks = [transcript]

    session.chunks = chunks

    try:
        build_vector_store(lecture_id, chunks, {"filename": file.filename})
    except Exception as e:
        # Non-fatal: Q&A won't work but notes are still available
        print(f"Warning: Vector store creation failed: {e}")

    sessions[lecture_id] = session

    # Clean up uploaded file
    upload_path.unlink(missing_ok=True)

    return {
        "lecture_id": lecture_id,
        "notes": notes,
        "message": "Lecture processed successfully",
    }


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Ask a question about a processed lecture (RAG-powered)."""
    if request.lecture_id not in sessions:
        raise HTTPException(status_code=404, detail="Lecture session not found")

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    try:
        result = query_lecture(request.lecture_id, request.question)
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {e}")


@router.get("/download-notes/{lecture_id}")
async def download_notes(lecture_id: str):
    """Download structured notes as a formatted .docx file."""
    if lecture_id not in sessions:
        raise HTTPException(status_code=404, detail="Lecture session not found")

    session = sessions[lecture_id]

    try:
        docx_buffer = generate_docx(session.notes)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DOCX generation failed: {e}")

    safe_name = Path(session.filename).stem or "lecture"
    filename = f"{safe_name}_notes.docx"

    return StreamingResponse(
        docx_buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/sessions", response_model=list[SessionInfo])
async def list_sessions():
    """List all active lecture sessions."""
    result = []
    for sid, session in sessions.items():
        result.append(SessionInfo(
            lecture_id=session.lecture_id,
            filename=session.filename,
            title=session.notes.get("title", "Untitled"),
            topic_count=session.notes.get("topic_count", 0),
            created_at=session.created_at,
        ))
    return result
