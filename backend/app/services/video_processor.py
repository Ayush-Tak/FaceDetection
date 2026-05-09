"""
Video processing pipeline.

Decodes video files frame-by-frame using PyAV (FFmpeg bindings),
runs face detection, draws ROI, and yields annotated frames.

No OpenCV — uses PyAV for decoding, Pillow for image conversion.
"""

import base64
import io
import logging
from typing import AsyncGenerator

import av
import numpy as np
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DetectionSession, ROIDetection
from app.services.face_detector import FaceDetector, FaceDetection
from app.services.roi_drawer import draw_roi

logger = logging.getLogger(__name__)


def frame_to_jpeg_base64(pil_image: Image.Image, quality: int = 80) -> str:
    """Convert a PIL Image to a base64-encoded JPEG string."""
    buffer = io.BytesIO()
    pil_image.save(buffer, format="JPEG", quality=quality)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def jpeg_bytes_to_pil(jpeg_bytes: bytes) -> Image.Image:
    """Convert raw JPEG bytes to a PIL Image."""
    return Image.open(io.BytesIO(jpeg_bytes)).convert("RGB")


async def process_video(
    video_path: str,
    session: DetectionSession,
    detector: FaceDetector,
    db: AsyncSession,
) -> AsyncGenerator[dict, None]:
    """
    Process a video file frame-by-frame.

    For each frame:
      1. Decode with PyAV
      2. Convert to PIL Image
      3. Run face detection
      4. Draw ROI if face found
      5. Store detection record in database
      6. Yield annotated frame + metadata

    Args:
        video_path: Path to the video file on disk.
        session: DetectionSession ORM object for this processing run.
        detector: Initialised FaceDetector instance.
        db: Async database session for storing ROI records.

    Yields:
        Dict with frame data: {"frame_number", "frame_b64", "detection"}
    """
    try:
        container = av.open(video_path)
    except av.error.FileNotFoundError:
        logger.error("Video file not found: %s", video_path)
        session.status = "failed"
        db.add(session)
        await db.commit()
        return

    video_stream = container.streams.video[0]
    fps = float(video_stream.average_rate) if video_stream.average_rate else 24.0
    total_frames = video_stream.frames or 0

    # Update session metadata
    session.fps = fps
    session.total_frames = total_frames
    session.status = "processing"
    db.add(session)
    await db.commit()

    frame_number = 0

    for frame in container.decode(video=0):
        frame_number += 1

        # PyAV frame → numpy → PIL
        img_array = frame.to_ndarray(format="rgb24")
        pil_image = Image.fromarray(img_array)

        # Detect face
        detection: FaceDetection | None = detector.detect(pil_image)

        # Draw ROI if face detected
        if detection:
            annotated = draw_roi(pil_image, detection)

            # Store in database
            timestamp_ms = int((frame_number / fps) * 1000) if fps > 0 else 0
            roi_record = ROIDetection(
                session_id=session.id,
                frame_number=frame_number,
                timestamp_ms=timestamp_ms,
                x=detection.x,
                y=detection.y,
                width=detection.width,
                height=detection.height,
                confidence=detection.confidence,
            )
            db.add(roi_record)
            await db.flush()
        else:
            annotated = pil_image

        # Convert to base64 JPEG
        frame_b64 = frame_to_jpeg_base64(annotated)

        yield {
            "frame_number": frame_number,
            "frame_b64": frame_b64,
            "detection": detection,
        }

    # Mark session as completed
    from datetime import datetime, timezone
    session.status = "completed"
    session.total_frames = frame_number
    session.completed_at = datetime.now(timezone.utc)
    db.add(session)
    await db.commit()

    container.close()
    logger.info("Processed %d frames for session %s", frame_number, session.id)
