"""
Face detection service using ONNX Runtime with the UltraFace model.

This module handles:
  - Image preprocessing (resize, normalize, transpose)
  - ONNX Runtime inference
  - Post-processing (anchor decoding, NMS)

No OpenCV is used — all image ops use Pillow and numpy.
"""

import logging
from dataclasses import dataclass

import numpy as np
import onnxruntime as ort
from PIL import Image

logger = logging.getLogger(__name__)

# UltraFace model input dimensions
INPUT_WIDTH = 320
INPUT_HEIGHT = 240


@dataclass
class FaceDetection:
    """Result of a single face detection."""
    x: int
    y: int
    width: int
    height: int
    confidence: float


def preprocess_frame(pil_image: Image.Image) -> tuple[np.ndarray, tuple[int, int]]:
    """
    Prepare a PIL image for UltraFace ONNX inference.

    Steps:
      1. Record original dimensions (for scaling boxes back)
      2. Resize to 320x240 (model input size)
      3. Convert to float32 numpy array
      4. Normalize: (pixel - 127) / 128
      5. Transpose from HWC to CHW
      6. Add batch dimension → (1, 3, 240, 320)

    Args:
        pil_image: RGB PIL Image of any size.

    Returns:
        Tuple of (preprocessed numpy array, original (width, height)).
    """
    original_size = pil_image.size  # (width, height)

    # Resize to model input
    resized = pil_image.resize((INPUT_WIDTH, INPUT_HEIGHT), Image.BILINEAR)

    # Convert to numpy float32
    img_array = np.array(resized, dtype=np.float32)

    # Normalize: map [0, 255] → roughly [-1, 1]
    img_array = (img_array - 127.0) / 128.0

    # HWC → CHW
    img_array = img_array.transpose(2, 0, 1)

    # Add batch dimension → (1, 3, H, W)
    img_array = np.expand_dims(img_array, axis=0)

    return img_array, original_size


def _nms(boxes: np.ndarray, scores: np.ndarray, iou_threshold: float) -> list[int]:
    """
    Non-Maximum Suppression — pure numpy implementation.

    Filters overlapping bounding boxes, keeping only the highest confidence
    detection for each region.

    Args:
        boxes: Array of shape (N, 4) with [x1, y1, x2, y2] format.
        scores: Array of shape (N,) with confidence scores.
        iou_threshold: IoU threshold above which boxes are suppressed.

    Returns:
        List of indices of boxes to keep.
    """
    if len(boxes) == 0:
        return []

    x1, y1, x2, y2 = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
    areas = (x2 - x1) * (y2 - y1)

    # Sort by confidence (descending)
    order = scores.argsort()[::-1]
    keep = []

    while order.size > 0:
        # Pick the box with highest confidence
        i = order[0]
        keep.append(int(i))

        if order.size == 1:
            break

        # Compute IoU with remaining boxes
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])

        w = np.maximum(0.0, xx2 - xx1)
        h = np.maximum(0.0, yy2 - yy1)
        intersection = w * h

        iou = intersection / (areas[i] + areas[order[1:]] - intersection + 1e-6)

        # Keep boxes with IoU below threshold
        remaining = np.where(iou <= iou_threshold)[0]
        order = order[remaining + 1]

    return keep


class FaceDetector:
    """
    ONNX Runtime-based face detector using the UltraFace model.

    Usage:
        detector = FaceDetector("models/version-RFB-320.onnx")
        detections = detector.detect(pil_image)
    """

    def __init__(
        self,
        model_path: str,
        confidence_threshold: float = 0.7,
        nms_iou_threshold: float = 0.3,
    ):
        """
        Load the ONNX model and configure detection thresholds.

        Args:
            model_path: Path to the .onnx model file.
            confidence_threshold: Minimum confidence to accept a detection.
            nms_iou_threshold: IoU threshold for Non-Maximum Suppression.
        """
        self.confidence_threshold = confidence_threshold
        self.nms_iou_threshold = nms_iou_threshold

        # Load ONNX model
        self.session = ort.InferenceSession(
            model_path,
            providers=["CPUExecutionProvider"],
        )
        self.input_name = self.session.get_inputs()[0].name
        logger.info("FaceDetector loaded: %s", model_path)

    def detect_all(self, pil_image: Image.Image) -> list[FaceDetection]:
        """
        Detect all faces in the given image.

        Args:
            pil_image: RGB PIL Image.

        Returns:
            List of FaceDetection objects, one per detected face.
        """
        # Ensure RGB
        if pil_image.mode != "RGB":
            pil_image = pil_image.convert("RGB")

        # Preprocess
        input_tensor, (orig_w, orig_h) = preprocess_frame(pil_image)

        # Run inference
        confidences, boxes = self.session.run(None, {self.input_name: input_tensor})

        # confidences shape: (1, N, 2) — [background, face]
        # boxes shape: (1, N, 4) — [x1, y1, x2, y2] normalized to [0, 1]
        face_scores = confidences[0, :, 1]
        all_boxes = boxes[0]

        # Filter by confidence threshold
        mask = face_scores > self.confidence_threshold
        filtered_scores = face_scores[mask]
        filtered_boxes = all_boxes[mask]

        if len(filtered_scores) == 0:
            return []

        # Apply NMS
        keep_indices = _nms(filtered_boxes, filtered_scores, self.nms_iou_threshold)

        if not keep_indices:
            return []

        detections = []
        for idx in keep_indices:
            score = float(filtered_scores[idx])
            box = filtered_boxes[idx]

            # Scale normalized coordinates back to original image size
            x1 = max(0, int(box[0] * orig_w))
            y1 = max(0, int(box[1] * orig_h))
            x2 = min(orig_w, int(box[2] * orig_w))
            y2 = min(orig_h, int(box[3] * orig_h))

            detections.append(FaceDetection(
                x=x1,
                y=y1,
                width=x2 - x1,
                height=y2 - y1,
                confidence=round(score, 4),
            ))

        return detections

    def detect(self, pil_image: Image.Image) -> FaceDetection | None:
        """
        Detect the highest-confidence face in the given image.

        Convenience wrapper around detect_all() for single-face use cases.
        """
        results = self.detect_all(pil_image)
        return results[0] if results else None
