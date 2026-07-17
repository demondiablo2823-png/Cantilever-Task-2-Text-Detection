import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)


def clean_ocr_text(raw_text: str) -> str:
    if not raw_text:
        return ""
    text = raw_text.strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[^\x09\x0A\x20-\x7E\x80-\xFF]", "", text)
    logger.debug("clean_ocr_text: %d chars in → %d chars out.", len(raw_text), len(text))
    return text


def truncate_text(text: str, max_chars: int = 500, ellipsis: str = "…") -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + ellipsis


def word_count(text: str) -> int:
    return len(text.split()) if text.strip() else 0


def generate_unique_id(prefix: str = "") -> str:
    unique_part = uuid.uuid4().hex[:12]
    return f"{prefix}{unique_part}"


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lstrip(".").lower()


def human_readable_size(size_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def utcnow_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


def register_template_filters(app) -> None:
    app.jinja_env.filters["clean_ocr"] = clean_ocr_text
    app.jinja_env.filters["word_count"] = word_count
    app.jinja_env.filters["human_size"] = human_readable_size
    logger.debug("Template filters registered: clean_ocr, word_count, human_size.")
