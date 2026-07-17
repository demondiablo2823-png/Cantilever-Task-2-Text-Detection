import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent


class Config:
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    DEBUG: bool = False
    TESTING: bool = False

    UPLOAD_FOLDER: Path = BASE_DIR / "uploads"
    SAMPLE_IMAGES_FOLDER: Path = BASE_DIR / "sample_images"
    DATASET_FOLDER: Path = BASE_DIR / "dataset"
    MAX_CONTENT_LENGTH: int = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS: set[str] = {
        "png", "jpg", "jpeg", "gif", "bmp", "tiff", "webp",
    }

    OCR_ENGINE: str = os.environ.get("OCR_ENGINE", "tesseract")
    TESSERACT_CMD: str = os.environ.get("TESSERACT_CMD", "tesseract")
    TESSERACT_LANG: str = os.environ.get("TESSERACT_LANG", "eng")

    PREPROCESSING_ENABLED: bool = True
    PREPROCESSING_GRAYSCALE: bool = True
    PREPROCESSING_DENOISE: bool = False
    PREPROCESSING_THRESHOLD: bool = True
    PREPROCESSING_DESKEW: bool = False

    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.environ.get("LOG_FORMAT", "plain")
    REQUEST_ID_HEADER: str = os.environ.get("REQUEST_ID_HEADER", "X-Request-ID")

    LOG_DATE_FORMAT: str = "%Y-%m-%dT%H:%M:%S"
    LOG_JSON_KEYS: tuple[str, ...] = (
        "timestamp",
        "level",
        "logger",
        "message",
        "module",
        "funcName",
        "lineno",
        "request_id",
    )

    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'instance' / 'ocr.db'}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False


class DevelopmentConfig(Config):
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"


class TestingConfig(Config):
    TESTING: bool = True
    DEBUG: bool = True
    UPLOAD_FOLDER: Path = BASE_DIR / "tests" / "tmp_uploads"
    WTF_CSRF_ENABLED: bool = False


class ProductionConfig(Config):
    DEBUG: bool = False
    LOG_LEVEL: str = "WARNING"
    LOG_FORMAT: str = "json"


config_by_name: dict[str, type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
