import pytest
import os
from PIL import Image

@pytest.fixture
def dummy_image():
    """Create a dummy RGB image for testing."""
    return Image.new("RGB", (640, 480), color="white")

@pytest.fixture
def test_video_path(tmp_path):
    """Create a dummy file representing a video."""
    video_file = tmp_path / "test_video.mp4"
    video_file.write_bytes(b"dummy video content")
    return str(video_file)
