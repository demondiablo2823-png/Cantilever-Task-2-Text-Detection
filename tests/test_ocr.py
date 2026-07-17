import base64
import io
from unittest.mock import patch

import pytest


@pytest.fixture()
def sample_image_bytes():
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAGQAAABkCAIAAAD/gAIDAAAA6ElEQVR4nO3QwQ3AIBDAsNL9dz5WIC+EZE8QZc3Mx5n/dsBLzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCjbP8QPFyqa8aAAAAABJRU5ErkJggg=="
    )


class TestValidators:
    def test_is_allowed_file_valid(self):
        from app.utils.validators import is_allowed_file
        assert is_allowed_file("test.png") is True
        assert is_allowed_file("test.jpg") is True
        assert is_allowed_file("test.jpeg") is True

    def test_is_allowed_file_invalid(self):
        from app.utils.validators import is_allowed_file
        assert is_allowed_file("test.exe") is False
        assert is_allowed_file("test.php") is False

    def test_is_allowed_file_case_insensitive(self):
        from app.utils.validators import is_allowed_file
        assert is_allowed_file("test.PNG") is True

    def test_is_file_size_ok(self):
        from app.utils.validators import is_file_size_ok
        assert is_file_size_ok(1024, 16 * 1024 * 1024) is True
        assert is_file_size_ok(20 * 1024 * 1024, 16 * 1024 * 1024) is False
        assert is_file_size_ok(0) is False

    def test_validate_upload_composite(self):
        from app.utils.validators import validate_upload
        ok, msg = validate_upload("test.jpg", 512000)
        assert ok is True
        ok, msg = validate_upload("test.exe", 512000)
        assert ok is False
        ok, msg = validate_upload("test.jpg", 20 * 1024 * 1024)
        assert ok is False


class TestHelpers:
    def test_clean_ocr_text(self):
        from app.utils.helpers import clean_ocr_text
        assert clean_ocr_text("  hello  ") == "hello"
        assert clean_ocr_text("A\n\n\nB") == "A\n\nB"
        assert clean_ocr_text("") == ""

    def test_truncate_text(self):
        from app.utils.helpers import truncate_text
        assert truncate_text("short", 100) == "short"
        assert len(truncate_text("A" * 200, 50)) == 51

    def test_word_count(self):
        from app.utils.helpers import word_count
        assert word_count("hello world") == 2
        assert word_count("") == 0
        assert word_count("   ") == 0

    def test_generate_unique_id(self):
        from app.utils.helpers import generate_unique_id
        assert generate_unique_id("img_").startswith("img_")
        assert generate_unique_id() != generate_unique_id()

    def test_get_file_extension(self):
        from app.utils.helpers import get_file_extension
        assert get_file_extension("scan.PNG") == "png"
        assert get_file_extension("doc.tar.gz") == "gz"

    def test_human_readable_size(self):
        from app.utils.helpers import human_readable_size
        assert "B" in human_readable_size(512)
        assert "MB" in human_readable_size(2 * 1024 * 1024)
        assert "GB" in human_readable_size(2 * 1024 * 1024 * 1024)


class TestRoutes:
    def test_index_page(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert b"upload-form" in resp.data

    def test_health_endpoint(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "ok"

    @patch("app.routes._run_ocr")
    def test_upload_missing_file(self, mock_ocr, client):
        resp = client.post("/upload", data={})
        assert resp.status_code in (302, 400)

    @patch("app.routes._run_ocr")
    def test_upload_with_file(self, mock_ocr, client, sample_image_bytes):
        from app.services.ocr_service import OCRResult
        mock_ocr.return_value = OCRResult(
            raw_text="Test",
            cleaned_text="Test",
            confidence=95.0,
            metadata={"word_count": 1, "char_count": 4}
        )
        resp = client.post(
            "/upload",
            data={"image": (io.BytesIO(sample_image_bytes), "test.png")},
            content_type="multipart/form-data",
            follow_redirects=True
        )
        assert resp.status_code == 200

    def test_batch_upload_no_files(self, client):
        resp = client.post("/batch-upload", data={})
        assert resp.status_code == 400

    @patch("app.routes._run_ocr")
    def test_batch_upload_with_files(self, mock_ocr, client, sample_image_bytes):
        from app.services.ocr_service import OCRResult
        mock_ocr.return_value = OCRResult(
            raw_text="Test",
            cleaned_text="Test",
            confidence=95.0,
            metadata={"word_count": 1, "char_count": 4}
        )
        resp = client.post(
            "/batch-upload",
            data={"images": (io.BytesIO(sample_image_bytes), "test.png")},
            content_type="multipart/form-data"
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total_files"] == 1


class TestOCRService:
    def test_default_config(self):
        from app.services.ocr_service import OCRService
        service = OCRService()
        assert service.tesseract_cmd == "tesseract"
        assert service.lang == "eng"

    def test_custom_config(self):
        from app.services.ocr_service import OCRService
        service = OCRService(tesseract_cmd="/usr/bin/tesseract", lang="fra")
        assert service.tesseract_cmd == "/usr/bin/tesseract"
        assert service.lang == "fra"

    def test_ocr_result_success(self):
        from app.services.ocr_service import OCRResult
        result = OCRResult(raw_text="hello")
        assert result.success is True
        assert result.display_text == "hello"

    def test_ocr_result_failure(self):
        from app.services.ocr_service import OCRResult
        result = OCRResult(error="failed")
        assert result.success is False
        assert result.error == "failed"

    def test_ocr_result_defaults(self):
        from app.services.ocr_service import OCRResult
        result = OCRResult()
        assert result.raw_text == ""
        assert result.engine == "tesseract"
        assert result.error is None


class TestImageProcessor:
    def test_default_flags(self):
        from app.services.image_processing import ImageProcessor
        processor = ImageProcessor()
        assert processor.grayscale is True
        assert processor.denoise is False
        assert processor.threshold is True
