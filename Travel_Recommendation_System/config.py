"""Application configuration supporting SQLite local development and MySQL 8.0 production."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Central configuration for Travel Recommendation System."""

    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-travel-companion-secret-change-in-prod")
    TEMPLATES_AUTO_RELOAD: bool = True
    DATABASE_URL: str = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'database' / 'bharat_india_v2.db').as_posix()}",
    )

    UPLOAD_FOLDER: Path = BASE_DIR / "static" / "uploads"
    DESTINATION_IMAGES_FOLDER: Path = BASE_DIR / "static" / "images" / "destinations"
    MAX_CONTENT_LENGTH: int = 10 * 1024 * 1024  # 10 MB upload cap
    ALLOWED_EXTENSIONS: set[str] = {"jpg", "jpeg", "png", "webp"}

    # Gemini Vision AI recognition settings
    GEMINI_API_KEY: str = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = (
        os.environ.get("GEMINI_VISION_MODEL")
        or os.environ.get("GEMINI_MODEL")
        or "gemini-3-flash-preview"
    ).strip()
    GEMINI_TIMEOUT_SECONDS: float = float(os.environ.get("GEMINI_TIMEOUT_SECONDS", "25"))
    CONFIDENCE_THRESHOLD: float = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.42"))

    # Weighted Recommendation Formula: S = w1*I + w2*G + w3*P + w4*C
    REC_WEIGHTS: dict[str, float] = {
        "image": 0.35,
        "geo": 0.30,
        "preference": 0.20,
        "social": 0.15,
    }
    DEFAULT_CLUSTER_RADIUS_KM: float = 120.0
