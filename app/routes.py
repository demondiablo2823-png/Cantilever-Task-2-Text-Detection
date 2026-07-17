import logging
import time
from pathlib import Path

from flask import (
    Blueprint, current_app, flash, jsonify, redirect,
    render_template, request, send_from_directory, url_for,
)
from werkzeug.datastructures import FileStorage

from app.services.file_service import FileService
from app.services.ocr_service import OCRResult, OCRService
from app.utils.validators import validate_upload

main_bp: Blueprint = Blueprint("main", __name__)
logger = logging.getLogger(__name__)


@main_bp.route("/", methods=["GET"])
def index():
    logger.debug("Serving index page.")
    return render_template("index.html", title="OCR App — Upload Image")


@main_bp.route("/upload", methods=["POST"])
def upload():
    start_time = time.perf_counter()
    logger.info("Upload request received — starting pipeline.")

    file: FileStorage | None = request.files.get("image")
    upload_folder: Path = Path(current_app.config["UPLOAD_FOLDER"])
    max_bytes: int = current_app.config.get("MAX_CONTENT_LENGTH", 16 * 1024 * 1024)
    allowed_ext: set[str] = current_app.config.get("ALLOWED_EXTENSIONS", set())

    if file is None or not file.filename:
        flash("Please select an image file before uploading.", "error")
        return redirect(url_for("main.index"))

    original_filename: str = file.filename

    ok, msg = validate_upload(
        filename=original_filename,
        file_size_bytes=request.content_length or 0,
        file_path=None,
        allowed_extensions=allowed_ext,
        max_bytes=max_bytes,
    )
    if not ok:
        logger.warning("Pre-save validation failed: %s", msg)
        flash(msg, "error")
        return redirect(url_for("main.index"))

    file_service = FileService(upload_folder=upload_folder)
    try:
        saved_path: Path = file_service.save_upload(file)
        logger.info("File saved: %s", saved_path.name)
    except (ValueError, OSError) as exc:
        logger.error("Save failed: %s", exc, exc_info=True)
        flash("Could not save the file. Please try again.", "error")
        return redirect(url_for("main.index"))

    actual_size: int = saved_path.stat().st_size
    ok, msg = validate_upload(
        filename=original_filename,
        file_size_bytes=actual_size,
        file_path=saved_path,
        allowed_extensions=allowed_ext,
        max_bytes=max_bytes,
    )
    if not ok:
        _safe_delete(file_service, saved_path)
        logger.warning("Post-save validation failed for '%s': %s", original_filename, msg)
        flash(msg, "error")
        return redirect(url_for("main.index"))

    ocr_result: OCRResult = _run_ocr(saved_path)

    if not ocr_result.success:
        flash(f"OCR error: {ocr_result.error}", "error")
        logger.error("OCR failed for '%s': %s", saved_path.name, ocr_result.error)

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
    preprocessing_status = ocr_result.metadata.get("preprocessed", False)
    logger.info(
        "Upload + OCR complete in %.2f ms: file=%s words=%d confidence=%s preprocessed=%s",
        elapsed_ms,
        saved_path.name,
        ocr_result.metadata.get("word_count", 0),
        ocr_result.confidence,
        preprocessing_status,
    )

    return render_template(
        "result.html",
        title="OCR App — Result",
        filename=saved_path.name,
        original_filename=original_filename,
        extracted_text=ocr_result.display_text if ocr_result.success else None,
        confidence=ocr_result.confidence,
        word_count=ocr_result.metadata.get("word_count", 0),
        char_count=ocr_result.metadata.get("char_count", 0),
        ocr_error=ocr_result.error,
        image_url=url_for("main.serve_upload", filename=saved_path.name),
        preprocessing=preprocessing_status,
    )


@main_bp.route("/batch-upload", methods=["POST"])
def batch_upload():
    start_time = time.perf_counter()
    logger.info("Batch upload request received — starting pipeline.")

    files = request.files.getlist("images")
    upload_folder: Path = Path(current_app.config["UPLOAD_FOLDER"])
    max_bytes: int = current_app.config.get("MAX_CONTENT_LENGTH", 16 * 1024 * 1024)
    allowed_ext: set[str] = current_app.config.get("ALLOWED_EXTENSIONS", set())

    if not files:
        return jsonify({"error": "No files provided. Please select at least one image."}), 400

    file_service = FileService(upload_folder=upload_folder)
    results: list[dict] = []
    total_success = 0
    total_errors = 0

    for file in files:
        if not file or not file.filename:
            total_errors += 1
            results.append({
                "filename": None,
                "success": False,
                "error": "Empty file name.",
            })
            continue

        original_filename: str = file.filename
        result_item: dict = {"filename": original_filename, "success": False, "error": None}

        ok, msg = validate_upload(
            filename=original_filename,
            file_size_bytes=request.content_length or 0,
            file_path=None,
            allowed_extensions=allowed_ext,
            max_bytes=max_bytes,
        )
        if not ok:
            result_item["error"] = msg
            results.append(result_item)
            total_errors += 1
            continue

        try:
            saved_path: Path = file_service.save_upload(file)
            logger.info("File saved: %s", saved_path.name)
        except (ValueError, OSError) as exc:
            result_item["error"] = f"Could not save file: {exc}"
            results.append(result_item)
            total_errors += 1
            continue

        actual_size: int = saved_path.stat().st_size
        ok, msg = validate_upload(
            filename=original_filename,
            file_size_bytes=actual_size,
            file_path=saved_path,
            allowed_extensions=allowed_ext,
            max_bytes=max_bytes,
        )
        if not ok:
            _safe_delete(file_service, saved_path)
            result_item["error"] = msg
            results.append(result_item)
            total_errors += 1
            continue

        ocr_result: OCRResult = _run_ocr(saved_path)

        result_item["success"] = ocr_result.success
        if ocr_result.success:
            result_item.update({
                "extracted_text": ocr_result.display_text,
                "confidence": ocr_result.confidence,
                "word_count": ocr_result.metadata.get("word_count", 0),
                "char_count": ocr_result.metadata.get("char_count", 0),
                "preprocessed": ocr_result.metadata.get("preprocessed", False),
                "image_url": url_for("main.serve_upload", filename=saved_path.name, _external=True),
            })
            total_success += 1
        else:
            result_item["error"] = ocr_result.error
            total_errors += 1
            result_item.update({
                "image_url": url_for("main.serve_upload", filename=saved_path.name, _external=True),
            })

        results.append(result_item)

    elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
    logger.info(
        "Batch upload complete in %.2f ms: files=%d success=%d errors=%d",
        elapsed_ms, len(files), total_success, total_errors,
    )

    return jsonify({
        "total_files": len(files),
        "successful": total_success,
        "failed": total_errors,
        "elapsed_ms": elapsed_ms,
        "results": results,
    })


@main_bp.route("/uploads/<path:filename>", methods=["GET"])
def serve_upload(filename: str):
    return send_from_directory(str(current_app.config["UPLOAD_FOLDER"]), filename)


@main_bp.route("/health", methods=["GET"])
def health():
    from flask import jsonify
    return jsonify({"status": "ok", "service": "ocr-web-app"})


def _run_ocr(image_path: Path) -> OCRResult:
    cfg = current_app.config
    service = OCRService(
        tesseract_cmd=cfg.get("TESSERACT_CMD", "tesseract"),
        lang=cfg.get("TESSERACT_LANG", "eng"),
        preprocess=cfg.get("PREPROCESSING_ENABLED", True),
        grayscale=cfg.get("PREPROCESSING_GRAYSCALE", True),
        denoise=cfg.get("PREPROCESSING_DENOISE", False),
        threshold=cfg.get("PREPROCESSING_THRESHOLD", True),
        deskew=cfg.get("PREPROCESSING_DESKEW", False),
        upscale=True,
    )
    logger.info(
        "Running OCR [cmd=%s, lang=%s, preprocess=%s, file=%s]",
        cfg.get("TESSERACT_CMD", "tesseract"),
        cfg.get("TESSERACT_LANG", "eng"),
        cfg.get("PREPROCESSING_ENABLED", True),
        image_path.name,
    )
    return service.extract_text(image_path)


def _safe_delete(file_service: FileService, path: Path) -> None:
    try:
        file_service.delete_file(path)
        logger.info("Cleaned up invalid upload: %s", path.name)
    except Exception as exc:
        logger.error("Cleanup failed for '%s': %s", path, exc)


@main_bp.app_errorhandler(404)
def not_found(error):
    logger.warning("404: %s", request.url)
    flash("Page not found.", "error")
    return render_template("index.html", title="404 — Not Found"), 404


@main_bp.app_errorhandler(413)
def request_entity_too_large(error):
    max_mb: int = current_app.config.get("MAX_CONTENT_LENGTH", 0) // (1024 * 1024)
    flash(f"File is too large. Maximum allowed size is {max_mb} MB.", "error")
    return redirect(url_for("main.index"))


@main_bp.app_errorhandler(500)
def internal_error(error):
    logger.error("500: %s", error, exc_info=True)
    flash("An unexpected error occurred. Please try again.", "error")
    return redirect(url_for("main.index"))
