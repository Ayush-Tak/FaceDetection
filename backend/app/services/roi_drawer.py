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


def draw_roi(pil_image: Image.Image, detection: FaceDetection) -> Image.Image:
    """
    Draw a bounding box rectangle on the image around the detected face.

    Args:
        pil_image: RGB PIL Image to annotate.
        detection: FaceDetection with bounding box coordinates.

    Returns:
        New PIL Image with the ROI rectangle drawn.
    """
    # Work on a copy to avoid mutating the original
    annotated = pil_image.copy()
    draw = ImageDraw.Draw(annotated)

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
    label = f"Face {detection.confidence:.0%}"
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    except (OSError, IOError):
        font = ImageFont.load_default()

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

    return annotated
