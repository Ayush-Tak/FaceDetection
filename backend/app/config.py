"""
Application settings loaded from environment variables.

Uses pydantic-settings to validate and type-check config values.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Central configuration — reads from environment / .env file."""

    # Database
    database_url: str = "postgresql+asyncpg://facedbuser:facedb_secret@postgres:5432/facedb"

    # File uploads
    upload_dir: str = "/app/uploads"
    max_upload_size_mb: int = 100

    # ONNX model
    onnx_model_path: str = "models/version-RFB-320.onnx"

    # Detection
    confidence_threshold: float = 0.7
    nms_iou_threshold: float = 0.3

    model_config = {"env_file": ".env", "extra": "ignore"}


# Singleton instance
settings = Settings()
