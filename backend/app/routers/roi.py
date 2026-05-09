"""
ROI data router — serves stored face detection results.

Endpoint:
  GET /api/roi/{session_id} — Return all ROI detections for a session
"""

import uuid
import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import DetectionSession, ROIDetection
from app.schemas import ROIDataResponse, DetectionRecord, SessionStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/roi", tags=["roi"])


@router.get("/{session_id}", response_model=ROIDataResponse)
async def get_roi_data(
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve all ROI detection records for a given session.

    Returns bounding box coordinates, confidence scores, and
    timing information for every frame where a face was detected.
    """
    # Validate UUID
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID format")

    # Fetch session
    result = await db.execute(
        select(DetectionSession).where(DetectionSession.id == session_uuid)
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Fetch all detections for this session, ordered by frame number
    detections_result = await db.execute(
        select(ROIDetection)
        .where(ROIDetection.session_id == session_uuid)
        .order_by(ROIDetection.frame_number)
    )
    detections = detections_result.scalars().all()

    return ROIDataResponse(
        session_id=session.id,
        total_frames=session.total_frames,
        detections_count=len(detections),
        detections=[
            DetectionRecord.model_validate(d) for d in detections
        ],
    )


@router.get("/{session_id}/status", response_model=SessionStatus)
async def get_session_status(
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Check the current processing status of a session."""
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session ID format")

    result = await db.execute(
        select(DetectionSession).where(DetectionSession.id == session_uuid)
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return SessionStatus.model_validate(session)
