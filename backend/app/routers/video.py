"""
Video router — handles video upload, processing, and streaming.

Endpoints:
  POST /api/video/upload — Receive a video file for processing
  WS   /ws/video/stream/{session_id} — Stream processed frames
  WS   /ws/video/live — Real-time webcam face detection
"""

import logging
import os
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import DetectionSession
from app.schemas import UploadResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/video", tags=["video"])

# Allowed video MIME types
ALLOWED_TYPES = {
    "video/mp4",
    "video/avi",
    "video/x-msvideo",
    "video/webm",
    "video/quicktime",
}


@router.post("/upload", response_model=UploadResponse, status_code=202)
async def upload_video(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a video file for face detection processing.

    Validates file type and size, saves to disk, creates a detection
    session, and returns a session_id for tracking.
    """
    # Validate content type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {file.content_type}. "
                   f"Allowed: {', '.join(ALLOWED_TYPES)}",
        )

    # Read file content
    content = await file.read()

    # Validate file size
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {settings.max_upload_size_mb}MB",
        )

    # Save file to disk
    file_id = str(uuid.uuid4())
    file_ext = os.path.splitext(file.filename or "video.mp4")[1]
    save_path = os.path.join(settings.upload_dir, f"{file_id}{file_ext}")

    os.makedirs(settings.upload_dir, exist_ok=True)
    with open(save_path, "wb") as f:
        f.write(content)

    # Create detection session
    session = DetectionSession(
        source_type="upload",
        source_filename=file.filename,
        status="pending",
    )
    db.add(session)
    await db.flush()
    await db.refresh(session)

    logger.info("Video uploaded: %s → session %s", file.filename, session.id)

    return UploadResponse(
        session_id=session.id,
        status="pending",
        message=f"Video '{file.filename}' uploaded. Connect to /ws/video/stream/{session.id} to view processing.",
    )
