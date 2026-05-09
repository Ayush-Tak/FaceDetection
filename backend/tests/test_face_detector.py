import pytest
import numpy as np
from PIL import Image
from app.services.face_detector import preprocess_frame, FaceDetector

def test_preprocess_frame(dummy_image):
    """Test image preprocessing for ONNX inference."""
    tensor, orig_size = preprocess_frame(dummy_image)
    
    assert orig_size == (640, 480)
    assert tensor.shape == (1, 3, 240, 320)
    assert tensor.dtype == np.float32

# Note: Full ONNX inference testing requires the actual model file.
# We are testing the preprocessing pipeline which is independent of the model load.
