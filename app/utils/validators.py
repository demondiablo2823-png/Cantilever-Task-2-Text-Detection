import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_ALLOWED_EXTENSIONS: frozenset[str] = frozenset({
    "png", "jpg", "jpeg", "gif", "bmp", "tiff", "webp",
})

DEFAULT_ALLOWED_MIME_TYPES: frozenset[str] = frozenset({
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/bmp",
    "image/tiff",
    "image/webp",
    "image/x-bmp",
    "image/x-ms-bmp",
})

_FORMAT_TO_MIME: dict[str, str] = {
    "png":  "image/png",
    "jpeg": "image/jpeg",
    "gif":  "image/gif",
    "bmp":  "image/bmp",
    "tiff": "image/tiff",
    "webp": "image/webp",
}

DEFAULT_MAX_BYTES: int = 16 * 1024 * 1024


def _detect_image_type(file_path: Path) -> str | None:
    try:
        with open(file_path, "rb") as f:
            header = f.read(16)
    except OSError:
        return None

    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if header.startswith(b"\xff\xd8"):
        return "jpeg"
    if header.startswith(b"GIF89a") or header.startswith(b"GIF87a"):
        return "gif"
    if header.startswith(b"BM"):
        return "bmp"
    if header[:4] in (b"II\x2a\x00", b"MM\x00\x2a"):
        return "tiff"
    if header.startswith(b"RIFF") and len(header) >= 8 and header[8:12] == b"WEBP":
        return "webp"
    return None


def is_allowed_file(
    filename: str,
    allowed_extensions: frozenset[str] | set[str] = DEFAULT_ALLOWED_EXTENSIONS,
) -> bool:
    if not filename or "." not in filename:
        logger.debug("is_allowed_file: '%s' — no extension found.", filename)
        return False
    ext: str = filename.rsplit(".", 1)[-1].lower()
    result: bool = ext in allowed_extensions
    logger.debug("is_allowed_file: '%s' ext='%s' → %s", filename, ext, result)
    return result


def is_file_size_ok(
    file_size_bytes: int,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> bool:
    result: bool = 0 < file_size_bytes <= max_bytes
    logger.debug(
        "is_file_size_ok: %d bytes, limit %d → %s",
        file_size_bytes, max_bytes, result,
    )
    return result


def get_mime_type(file_path: object) -> str | None:
    file_path = Path(file_path)
    if not file_path.exists():
        logger.warning("get_mime_type: file does not exist: %s", file_path)
        return None
    img_type = _detect_image_type(file_path)
    if img_type:
        mime: str = _FORMAT_TO_MIME.get(img_type, f"image/{img_type}")
        logger.debug("get_mime_type: detected '%s' → %s", img_type, mime)
        return mime
    logger.debug("get_mime_type: could not detect MIME type for %s", file_path)
    return None


def is_allowed_mime_type(
    file_path: Path,
    allowed_mime_types: frozenset[str] | set[str] = DEFAULT_ALLOWED_MIME_TYPES,
) -> bool:
    detected: str | None = get_mime_type(file_path)
    if detected is None:
        logger.warning("is_allowed_mime_type: could not detect MIME for %s", file_path)
        return False
    result: bool = detected in allowed_mime_types
    logger.debug(
        "is_allowed_mime_type: detected='%s' allowed=%s → %s",
        detected, result, file_path.name,
    )
    return result


def is_image_readable(file_path: Path) -> tuple[bool, str]:
    try:
        from PIL import Image
    except ImportError:
        logger.warning("Pillow not installed — skipping image readability check.")
        return True, ""

    try:
        with Image.open(file_path) as img:
            img.verify()
    except Exception as exc:
        msg = f"Image file appears to be corrupted or invalid: {exc}"
        logger.warning("is_image_readable: %s", msg)
        return False, msg
    else:
        logger.debug("is_image_readable: %s is a valid image", file_path.name)
        return True, ""


def validate_upload(
    filename: str,
    file_size_bytes: int,
    file_path: Path | None = None,
    allowed_extensions: frozenset[str] | set[str] = DEFAULT_ALLOWED_EXTENSIONS,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> tuple[bool, str]:
    if not is_allowed_file(filename, allowed_extensions):
        allowed_str = ", ".join(sorted(allowed_extensions))
        return False, (
            f"File extension not allowed. "
            f"Allowed types: {allowed_str}. "
            f"Please upload a supported image format."
        )

    if not is_file_size_ok(file_size_bytes, max_bytes):
        max_mb = max_bytes // (1024 * 1024)
        return False, (
            f"File exceeds the size limit of {max_mb} MB. "
            f"Please compress or resize your image and try again."
        )

    if file_path is not None:
        if not is_allowed_mime_type(file_path):
            return False, (
                "The file's actual format does not match its extension. "
                "Please ensure the file is a valid image."
            )

        readable, msg = is_image_readable(file_path)
        if not readable:
            return False, msg

    return True, ""
