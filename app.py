import logging
import os
import signal
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

from app import create_app

env: str = os.environ.get("APP_ENV", "development")


def _handle_signal(signum: int, frame) -> None:
    signal_name = signal.Signals(signum).name
    logger.info("Received %s — shutting down gracefully...", signal_name)
    sys.exit(0)


signal.signal(signal.SIGTERM, _handle_signal)
signal.signal(signal.SIGINT, _handle_signal)

try:
    app = create_app(env)
except Exception as exc:
    logger.critical("Failed to create application: %s", exc, exc_info=True)
    sys.exit(1)

if __name__ == "__main__":
    host: str = os.environ.get("FLASK_HOST", "0.0.0.0")
    port: int = int(os.environ.get("PORT", 5000))
    debug: bool = app.config.get("DEBUG", True)

    logger.info("Starting OCR development server on http://%s:%d", host, port)
    logger.info("Environment: %s | Debug: %s", env, debug)

    try:
        app.run(host=host, port=port, debug=debug)
    except Exception as exc:
        logger.critical("Server crashed: %s", exc, exc_info=True)
        sys.exit(1)
