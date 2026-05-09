"""
Pydantic schemas for API request/response validation.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


# ── ROI Bounding Box ──────────────────────────────────────

class ROIBox(BaseModel):
    """Axis-aligned bounding box for a detected face."""
    x: int = Field(description="Top-left X coordinate")
    y: int = Field(description="Top-left Y coordinate")
    width: int = Field(description="Box width in pixels")
    height: int = Field(description="Box height in pixels")


# ── Detection Record ──────────────────────────────────────

class DetectionRecord(BaseModel):
    """A single frame's detection result."""
    frame_number: int
    timestamp_ms: int
    x: int
    y: int
    width: int
    height: int
    confidence: float

    model_config = {"from_attributes": True}


# ── Session Responses ─────────────────────────────────────

class UploadResponse(BaseModel):
    """Response after uploading a video file."""
    session_id: uuid.UUID
    status: str
    message: str


class SessionStatus(BaseModel):
    """Current status of a detection session."""
    session_id: uuid.UUID
    source_type: str
    source_filename: str | None
    total_frames: int | None
    fps: float | None
    status: str
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


# ── ROI Data Response ─────────────────────────────────────

class ROIDataResponse(BaseModel):
    """Full ROI data for a session."""
    session_id: uuid.UUID
    total_frames: int | None
    detections_count: int
    detections: list[DetectionRecord]


# ── WebSocket Frame Message ───────────────────────────────

class FrameMessage(BaseModel):
    """Message sent over WebSocket per processed frame."""
    frame_number: int
    roi: ROIBox | None = None
    confidence: float | None = None
    frame: str = Field(description="Base64-encoded JPEG image")
