"""BioAgent FastAPI application."""

from __future__ import annotations

import asyncio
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
    allow_origins=["*"],
    allow_credentials=False,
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

    Sends SSE keepalive comments every 15 seconds to prevent proxy timeouts
    on free-tier hosts (Render, etc.) which cut idle connections.
    """
    async def event_stream():
        queue: asyncio.Queue[str | None] = asyncio.Queue()

        async def produce() -> None:
            try:
                async for chunk in run_agent(message, file_path, metadata_path):
                    await queue.put(chunk)
            finally:
                await queue.put(None)  # sentinel

        producer = asyncio.create_task(produce())

        while True:
            try:
                item = await asyncio.wait_for(queue.get(), timeout=15.0)
                if item is None:
                    break
                yield item
            except asyncio.TimeoutError:
                # Send SSE comment as keepalive — browsers ignore these
                yield ": keepalive\n\n"

        await producer

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
