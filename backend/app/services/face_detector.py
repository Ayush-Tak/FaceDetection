"""
Face detection service using ONNX Runtime with the UltraFace model.

This module handles:
  - Image preprocessing (resize, normalize, transpose)
  - ONNX Runtime inference
  - Post-processing (anchor decoding, NMS)

No OpenCV is used — all image ops use Pillow and numpy.
"""

import numpy as np
from PIL import Image


# UltraFace model input dimensions
INPUT_WIDTH = 320
INPUT_HEIGHT = 240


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
