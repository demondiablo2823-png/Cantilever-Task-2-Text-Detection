from __future__ import annotations

import json
import logging
import traceback
import uuid
from typing import Any

from flask import Flask, Request, current_app, jsonify, render_template_string, request
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code: int = 500
    default_message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None, *, payload: dict[str, Any] | None = None) -> None:
        super().__init__(message or self.default_message)
        self.message = message or self.default_message
        self.payload = payload or {}

    def to_dict(self) -> dict[str, Any]:
        rv = {"error": self.__class__.__name__, "message": self.message}
        rv.update(self.payload)
        return rv


class ValidationError(AppError):
    status_code = 400
    default_message = "Validation failed."


class OCRProcessingError(AppError):
    status_code = 422
    default_message = "OCR processing failed."


class NotFoundError(AppError):
    status_code = 404
    default_message = "Resource not found."


class ConflictError(AppError):
    status_code = 409
    default_message = "Resource conflict."


def _is_api_request(req: Request) -> bool:
    accept = req.headers.get("Accept", "")
    return req.path.startswith("/api/") or req.path == "/health" or "json" in accept


def _make_error_response(status: int, message: str, exc: Exception | None = None) -> tuple[Any, int]:
    if _is_api_request(request):
        body: dict[str, Any] = {"error": message, "status": status}
        if current_app.debug and exc is not None:
            body["traceback"] = traceback.format_exc()
        return jsonify(body), status
    html = f"""
    <!doctype html>
    <html>
        <head><title>Error {status}</title></head>
        <body>
            <h1>Error {status}</h1>
            <p>{message}</p>
        </body>
    </html>
    """
    return render_template_string(html), status


class ErrorHandlerRegistry:
    @classmethod
    def register_all(cls, app: Flask) -> None:
        app.register_error_handler(AppError, cls.handle_app_error)
        app.register_error_handler(OCRProcessingError, cls.handle_app_error)
        app.register_error_handler(HTTPException, cls.handle_http_exception)
        app.register_error_handler(Exception, cls.handle_generic_exception)
        app.register_error_handler(400, cls.handle_bad_request)
        app.register_error_handler(403, cls.handle_forbidden)
        app.register_error_handler(404, cls.handle_not_found)
        app.register_error_handler(413, cls.handle_request_entity_too_large)
        app.register_error_handler(429, cls.handle_rate_limit)
        app.register_error_handler(500, cls.handle_internal_server_error)

    @staticmethod
    def handle_app_error(exc: AppError) -> tuple[Any, int]:
        if _is_api_request(request):
            response = jsonify(exc.to_dict())
            response.status_code = exc.status_code
            return response, exc.status_code
        return _make_error_response(exc.status_code, exc.message, exc)

    @staticmethod
    def handle_http_exception(exc: HTTPException) -> tuple[Any, int]:
        if _is_api_request(request):
            return jsonify({"error": exc.description, "status": exc.code}), exc.code or 500
        return _make_error_response(exc.code or 500, exc.description or "Error", exc)

    @staticmethod
    def handle_generic_exception(exc: Exception) -> tuple[Any, int]:
        logger.exception("Unhandled exception: %s", exc)
        return _make_error_response(500, "An unexpected error occurred.", exc)

    @staticmethod
    def handle_bad_request(exc: Exception) -> tuple[Any, int]:
        return _make_error_response(400, "Bad request.", exc)

    @staticmethod
    def handle_forbidden(exc: Exception) -> tuple[Any, int]:
        return _make_error_response(403, "Forbidden.", exc)

    @staticmethod
    def handle_not_found(exc: Exception) -> tuple[Any, int]:
        return _make_error_response(404, "Not found.", exc)

    @staticmethod
    def handle_request_entity_too_large(exc: Exception) -> tuple[Any, int]:
        max_mb: int = current_app.config.get("MAX_CONTENT_LENGTH", 0) // (1024 * 1024)
        message = f"File is too large. Maximum allowed size is {max_mb} MB."
        return _make_error_response(413, message, exc)

    @staticmethod
    def handle_rate_limit(exc: Exception) -> tuple[Any, int]:
        return _make_error_response(429, "Too many requests. Please try again later.", exc)

    @staticmethod
    def handle_internal_server_error(exc: Exception) -> tuple[Any, int]:
        return _make_error_response(500, "Internal server error.", exc)
