"""BioAgent FastAPI application."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .agent import run_agent

app = FastAPI(title="BioAgent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Temp directory for uploaded files
UPLOAD_DIR = Path(tempfile.gettempdir()) / "bioagent_uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)) -> dict[str, str]:
    """Accept a CSV file upload, save to temp storage, return the path."""
    filename = file.filename or "upload.csv"
    dest = UPLOAD_DIR / filename
    content = await file.read()
    dest.write_bytes(content)
    return {"path": str(dest), "filename": filename}


@app.get("/chat")
async def chat(
    message: str,
    file_path: str | None = None,
    metadata_path: str | None = None,
) -> StreamingResponse:
    """SSE streaming endpoint — runs the agent and streams events back.

    Query params:
      message      — the user's analysis request
      file_path    — (optional) path to uploaded counts CSV
      metadata_path — (optional) path to uploaded metadata CSV
    """
    async def event_stream():
        async for chunk in run_agent(message, file_path, metadata_path):
            yield chunk

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
