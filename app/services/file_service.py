import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)


class FileService:
    def __init__(self, upload_folder: Path) -> None:
        self.upload_folder = Path(upload_folder).resolve()
        self._ensure_upload_folder()
        logger.debug("FileService initialised [upload_folder=%s]", self.upload_folder)

    def save_upload(self, file: FileStorage) -> Path:
        if not file or not file.filename:
            raise ValueError("No file or empty filename provided.")

        original_name: str = secure_filename(file.filename)
        if not original_name:
            raise ValueError(
                f"Filename '{file.filename}' is invalid after sanitisation."
            )

        unique_name: str = self._unique_filename(original_name)
        save_path: Path = self.upload_folder / unique_name

        file.save(str(save_path))
        logger.info("File saved [original=%s, saved_as=%s]", file.filename, save_path)
        return save_path

    def delete_file(self, file_path: Path) -> bool:
        resolved: Path = Path(file_path).resolve()

        if not str(resolved).startswith(str(self.upload_folder)):
            raise ValueError(
                f"Refusing to delete '{resolved}': path is outside upload_folder."
            )

        if not resolved.exists():
            logger.warning("delete_file: file does not exist: %s", resolved)
            return False

        resolved.unlink()
        logger.info("Deleted file: %s", resolved)
        return True

    def list_uploads(self) -> list[Path]:
        if not self.upload_folder.exists():
            return []

        files = sorted(
            p for p in self.upload_folder.iterdir() if p.is_file()
        )
        logger.debug("list_uploads: found %d file(s).", len(files))
        return files

    def get_file_path(self, filename: str) -> Path:
        safe_name: str = secure_filename(filename)
        resolved: Path = (self.upload_folder / safe_name).resolve()

        if not str(resolved).startswith(str(self.upload_folder)):
            raise ValueError(
                f"Refusing to access '{resolved}': path is outside upload_folder."
            )

        if not resolved.exists():
            raise FileNotFoundError(
                f"Uploaded file not found: '{safe_name}'"
            )

        return resolved

    def _ensure_upload_folder(self) -> None:
        self.upload_folder.mkdir(parents=True, exist_ok=True)
        logger.debug("Upload folder ensured: %s", self.upload_folder)

    def _unique_filename(self, original_name: str) -> str:
        timestamp: str = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")
        uid: str = uuid.uuid4().hex[:8]
        return f"{timestamp}_{uid}_{original_name}"


def save_upload(file: FileStorage, upload_folder: Path) -> Path:
    service = FileService(upload_folder=upload_folder)
    return service.save_upload(file)
