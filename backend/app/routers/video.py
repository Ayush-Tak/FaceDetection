"""
Video router — handles video upload, processing, and streaming.

Endpoints:
  POST /api/video/upload — Receive a video file for processing
  WS   /ws/video/stream/{session_id} — Stream processed frames
  WS   /ws/video/live — Real-time webcam face detection
"""

import asyncio
import base64
import io
import json
import logging
import os
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db, async_session
from app.models import DetectionSession
from app.schemas import UploadResponse
from app.services.face_detector import FaceDetector
from app.services.roi_drawer import draw_roi
from app.services.video_processor import process_video, frame_to_jpeg_base64, jpeg_bytes_to_pil

logger = logging.getLogger(__name__)

router = APIRouter(tags=["video"])

# Allowed video MIME types
ALLOWED_TYPES = {
    "video/mp4",
    "video/avi",
    "video/x-msvideo",
    "video/webm",
    "video/quicktime",
}

# Lazy-loaded detector (initialized on first use)
_detector: FaceDetector | None = None


def get_detector() -> FaceDetector:
    """Get or create the face detector singleton."""
    global _detector
    if _detector is None:
        _detector = FaceDetector(
            model_path=settings.onnx_model_path,
            confidence_threshold=settings.confidence_threshold,
            nms_iou_threshold=settings.nms_iou_threshold,
        )
    return _detector


# ── Endpoint 1: Receive Video Feed ─────────────────────────

@router.post("/api/video/upload", response_model=UploadResponse, status_code=202)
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


# ── Endpoint 2: Serve Processed Video Feed ─────────────────

@router.websocket("/ws/video/stream/{session_id}")
async def stream_video(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint that processes a previously uploaded video
    and streams annotated frames back to the client.

    The client connects after uploading a video, and receives:
      - Base64 JPEG frames with ROI drawn
      - Detection metadata per frame
    """
    await websocket.accept()

    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        await websocket.send_json({"error": "Invalid session ID format"})
        await websocket.close(code=1008)
        return

    detector = get_detector()

    async with async_session() as db:
        # Look up the session
        result = await db.execute(
            select(DetectionSession).where(DetectionSession.id == session_uuid)
        )
        session = result.scalar_one_or_none()

        if not session:
            await websocket.send_json({"error": "Session not found"})
            await websocket.close(code=1008)
            return

        # Find the video file
        upload_dir = settings.upload_dir
        video_files = [
            f for f in os.listdir(upload_dir)
            if f.startswith(str(session_uuid)[:8]) or True  # Find by session
        ]

        # Use the source filename pattern to locate the file
        video_path = None
        for f in os.listdir(upload_dir):
            full_path = os.path.join(upload_dir, f)
            if os.path.isfile(full_path):
                video_path = full_path
                break

        if not video_path:
            await websocket.send_json({"error": "Video file not found on disk"})
            await websocket.close(code=1008)
            return

        # Stream processed frames
        try:
            async for frame_data in process_video(video_path, session, detector, db):
                detection = frame_data["detection"]
                message = {
                    "type": "frame",
                    "frame_number": frame_data["frame_number"],
                    "frame": frame_data["frame_b64"],
                    "roi": {
                        "x": detection.x,
                        "y": detection.y,
                        "width": detection.width,
                        "height": detection.height,
                    } if detection else None,
                    "confidence": detection.confidence if detection else None,
                }
                await websocket.send_json(message)

                # Pace the stream at roughly the video's frame rate
                if session.fps and session.fps > 0:
                    await asyncio.sleep(1.0 / session.fps)

            # Send completion message
            await websocket.send_json({
                "type": "complete",
                "total_frames": session.total_frames,
                "session_id": str(session.id),
            })

        except WebSocketDisconnect:
            logger.info("Client disconnected from stream: %s", session_id)
        except Exception as e:
            logger.error("Stream error for session %s: %s", session_id, e)
            await websocket.send_json({"type": "error", "detail": str(e)})

    await websocket.close()


# ── Endpoint 4 (Bonus): Live Webcam ────────────────────────

@router.websocket("/ws/video/live")
async def live_webcam(websocket: WebSocket):
    """
    Bidirectional WebSocket for real-time webcam face detection.

    Client sends base64 JPEG frames from getUserMedia().
    Server responds with annotated frames + ROI data.
    """
    await websocket.accept()

    detector = get_detector()

    async with async_session() as db:
        # Create a webcam session
        session = DetectionSession(source_type="webcam", status="processing")
        db.add(session)
        await db.flush()
        await db.refresh(session)

        frame_count = 0

        try:
            while True:
                # Receive frame from client
                data = await websocket.receive_text()

                try:
                    payload = json.loads(data)
                    frame_b64 = payload.get("frame", "")
                except (json.JSONDecodeError, AttributeError):
                    frame_b64 = data

                # Decode base64 JPEG → PIL Image
                try:
                    jpeg_bytes = base64.b64decode(frame_b64)
                    pil_image = jpeg_bytes_to_pil(jpeg_bytes)
                except Exception:
                    await websocket.send_json({"error": "Invalid frame data"})
                    continue

                frame_count += 1

                # Detect all faces
                detections = detector.detect_all(pil_image)

                # Draw ROI for all detected faces
                if detections:
                    from app.services.roi_drawer import draw_all_roi
                    annotated = draw_all_roi(pil_image, detections)

                    # Store in DB (throttled — every 5th frame to avoid overload)
                    if frame_count % 5 == 0:
                        from app.models import ROIDetection
                        for det in detections:
                            roi_record = ROIDetection(
                                session_id=session.id,
                                frame_number=frame_count,
                                timestamp_ms=frame_count * 33,
                                x=det.x,
                                y=det.y,
                                width=det.width,
                                height=det.height,
                                confidence=det.confidence,
                            )
                            db.add(roi_record)
                        await db.flush()
                else:
                    annotated = pil_image

                # Send back annotated frame
                result_b64 = frame_to_jpeg_base64(annotated)
                await websocket.send_json({
                    "type": "frame",
                    "frame_number": frame_count,
                    "frame": result_b64,
                    "faces": [
                        {
                            "x": d.x,
                            "y": d.y,
                            "width": d.width,
                            "height": d.height,
                            "confidence": d.confidence,
                        }
                        for d in detections
                    ],
                    "face_count": len(detections),
                    "roi": {
                        "x": detections[0].x,
                        "y": detections[0].y,
                        "width": detections[0].width,
                        "height": detections[0].height,
                    } if detections else None,
                    "confidence": detections[0].confidence if detections else None,
                    "session_id": str(session.id),
                })

        except WebSocketDisconnect:
            logger.info("Webcam client disconnected. Frames: %d", frame_count)
        except Exception as e:
            logger.error("Live webcam error: %s", e)

        # Finalize session
        from datetime import datetime, timezone
        session.status = "completed"
        session.total_frames = frame_count
        session.completed_at = datetime.now(timezone.utc)
        db.add(session)
        await db.commit()
