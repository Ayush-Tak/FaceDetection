"""
ROI drawing service using Pillow.

Draws axis-aligned bounding boxes on frames — no OpenCV.
"""

from PIL import Image, ImageDraw, ImageFont

from app.services.face_detector import FaceDetection


# ROI styling
ROI_COLOR = (0, 255, 100)     # Bright green
ROI_LINE_WIDTH = 3
LABEL_BG_COLOR = (0, 255, 100, 180)
LABEL_TEXT_COLOR = (0, 0, 0)

# Cache the font to avoid reloading on every frame
_cached_font = None


def _get_font():
    """Load and cache the label font."""
    global _cached_font
    if _cached_font is None:
        try:
            _cached_font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14
            )
        except (OSError, IOError):
            _cached_font = ImageFont.load_default()
    return _cached_font


def _draw_single_roi(draw: ImageDraw.Draw, detection: FaceDetection, index: int = 0):
    """Draw a single bounding box and confidence label."""
    # Bounding box corners
    x1, y1 = detection.x, detection.y
    x2, y2 = detection.x + detection.width, detection.y + detection.height

    # Draw rectangle
    draw.rectangle(
        [x1, y1, x2, y2],
        outline=ROI_COLOR,
        width=ROI_LINE_WIDTH,
    )

    # Draw confidence label above the box
    label = f"Face #{index + 1} {detection.confidence:.0%}"
    font = _get_font()

    # Get text bounding box for background sizing
    text_bbox = draw.textbbox((0, 0), label, font=font)
    text_w = text_bbox[2] - text_bbox[0]
    text_h = text_bbox[3] - text_bbox[1]

    # Label background
    label_y = max(0, y1 - text_h - 6)
    draw.rectangle(
        [x1, label_y, x1 + text_w + 8, label_y + text_h + 6],
        fill=ROI_COLOR,
    )
    draw.text(
        (x1 + 4, label_y + 2),
        label,
        fill=LABEL_TEXT_COLOR,
        font=font,
    )


def draw_roi(pil_image: Image.Image, detection: FaceDetection) -> Image.Image:
    """
    Draw a bounding box rectangle on the image around a detected face.

    Args:
        pil_image: RGB PIL Image to annotate.
        detection: FaceDetection with bounding box coordinates.

    Returns:
        New PIL Image with the ROI rectangle drawn.
    """
    annotated = pil_image.copy()
    draw = ImageDraw.Draw(annotated)
    _draw_single_roi(draw, detection, 0)
    return annotated


def draw_all_roi(pil_image: Image.Image, detections: list[FaceDetection]) -> Image.Image:
    """
    Draw bounding boxes for all detected faces on the image.

    Args:
        pil_image: RGB PIL Image to annotate.
        detections: List of FaceDetection objects.

    Returns:
        New PIL Image with all ROI rectangles drawn.
    """
    annotated = pil_image.copy()
    draw = ImageDraw.Draw(annotated)
    for i, det in enumerate(detections):
        _draw_single_roi(draw, det, i)
    return annotated
