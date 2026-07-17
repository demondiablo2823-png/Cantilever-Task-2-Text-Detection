import json
import logging
import os
import sys
from pathlib import Path

from flask import Flask

from config import config_by_name

logger = logging.getLogger(__name__)


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_dict: dict[str, object] = {
            "timestamp": self.formatTime(record, datefmt="%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "lineno": record.lineno,
        }
        request_id = getattr(record, "request_id", None)
        if request_id is not None:
            log_dict["request_id"] = request_id
        if record.exc_info:
            log_dict["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(log_dict, default=str)


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        from flask import g, has_request_context
        if has_request_context():
            record.request_id = getattr(g, "request_id", None)
        else:
            record.request_id = None
        return True


def create_app(env: str | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    resolved_env: str = env or os.environ.get("APP_ENV", "default")
    config_class = config_by_name.get(resolved_env, config_by_name["default"])
    app.config.from_object(config_class)

    _configure_logging(app)
    logger.info("OCR application starting [env=%s]", resolved_env)

    _ensure_directories(app)
    _init_extensions(app)
    _register_error_handlers(app)
    _register_request_id_hook(app)
    _register_blueprints(app)

    logger.info("Flask application created successfully.")
    return app


def _configure_logging(app: Flask) -> None:
    log_level_str: str = app.config.get("LOG_LEVEL", "INFO")
    log_format: str = app.config.get("LOG_FORMAT", "plain").lower()
    log_level: int = getattr(logging, log_level_str.upper(), logging.INFO)

    root_logger = logging.getLogger()
    if root_logger.handlers:
        root_logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    if log_format == "json":
        formatter: logging.Formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s — %(message)s [request_id=%(request_id)s]"
        )

    handler.setFormatter(formatter)
    handler.addFilter(RequestIdFilter())

    root_logger.setLevel(log_level)
    root_logger.addHandler(handler)

    logger.debug("Logging configured [level=%s, format=%s]", log_level_str, log_format)


def _ensure_directories(app: Flask) -> None:
    dirs: list[Path] = [
        Path(app.config["UPLOAD_FOLDER"]),
        Path(app.config["SAMPLE_IMAGES_FOLDER"]),
    ]
    for directory in dirs:
        directory.mkdir(parents=True, exist_ok=True)
        logger.debug("Directory ensured: %s", directory)


def _init_extensions(app: Flask) -> None:
    from app.utils.helpers import register_template_filters
    register_template_filters(app)
    logger.debug("Extensions and template filters initialised.")


def _register_blueprints(app: Flask) -> None:
    from app.routes import main_bp
    app.register_blueprint(main_bp)
    logger.debug("Blueprint registered: 'main'")


def _register_error_handlers(app: Flask) -> None:
    from app.error_handlers import ErrorHandlerRegistry
    ErrorHandlerRegistry.register_all(app)
    logger.debug("Error handlers registered.")


def _register_request_id_hook(app: Flask) -> None:
    import uuid as _uuid

    @app.before_request
    def _set_request_id() -> None:
        from flask import g
        g.request_id = _uuid.uuid4().hex[:12]
