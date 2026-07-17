from unittest.mock import MagicMock, patch

import pytest


class TestOCRServiceInit:

    def test_default_params(self):
        from app.services.ocr_service import OCRService

        service = OCRService()
        assert service.tesseract_cmd == "tesseract"
        assert service.lang == "eng"
        assert service.config == "--psm 3 --oem 1"

    def test_custom_params(self):
        from app.services.ocr_service import OCRService

        service = OCRService(tesseract_cmd="/usr/bin/tesseract", lang="fra+eng")
        assert service.tesseract_cmd == "/usr/bin/tesseract"
        assert service.lang == "fra+eng"

    def test_preprocessing_flags(self):
        from app.services.ocr_service import OCRService

        service = OCRService(preprocess=False, grayscale=False, denoise=True)
        assert service.preprocess is False
        assert service.grayscale is False
        assert service.denoise is True

    def test_default_preprocessing(self):
        from app.services.ocr_service import OCRService

        service = OCRService()
        assert service.preprocess is True
        assert service.grayscale is True
        assert service.denoise is False
        assert service.threshold is True
        assert service.deskew is False
        assert service.upscale is True


class TestOCRResult:

    def test_success_no_error(self):
        from app.services.ocr_service import OCRResult

        result = OCRResult(raw_text="hello")
        assert result.success is True

    def test_failure_with_error(self):
        from app.services.ocr_service import OCRResult

        result = OCRResult(error="Something went wrong")
        assert result.success is False

    def test_display_text_prefers_cleaned(self):
        from app.services.ocr_service import OCRResult

        result = OCRResult(raw_text="  hello  ", cleaned_text="hello")
        assert result.display_text == "hello"

    def test_display_text_falls_back_to_raw(self):
        from app.services.ocr_service import OCRResult

        result = OCRResult(raw_text="hello")
        assert result.display_text == "hello"

    def test_default_values(self):
        from app.services.ocr_service import OCRResult

        result = OCRResult()
        assert result.raw_text == ""
        assert result.confidence is None
        assert result.engine == "tesseract"
        assert result.error is None

    def test_metadata_default(self):
        from app.services.ocr_service import OCRResult

        result = OCRResult()
        assert isinstance(result.metadata, dict)

    def test_with_full_metadata(self):
        from app.services.ocr_service import OCRResult

        result = OCRResult(
            raw_text="test",
            confidence=95.5,
            metadata={"word_count": 1, "char_count": 4, "lang": "eng"},
        )
        assert result.metadata["word_count"] == 1
        assert result.metadata["char_count"] == 4


def _make_test_png(tmp_path, name="test.png"):
    from PIL import Image as PILImage
    p = tmp_path / name
    PILImage.new("RGB", (10, 10), color="white").save(p, "PNG")
    return p


class TestOCRServiceExtractText:

    @patch("app.services.ocr_service.pytesseract")
    def test_extract_text_success(self, mock_pytesseract, tmp_path):
        from app.services.ocr_service import OCRService

        mock_pytesseract.image_to_string.return_value = "Hello World"
        mock_pytesseract.image_to_data.return_value = {
            "conf": ["-1", "95", "-1", "98"]
        }

        service = OCRService(preprocess=False)
        test_img = _make_test_png(tmp_path)

        result = service.extract_text(test_img)
        assert result.raw_text == "Hello World"
        assert result.success is True

    @patch("app.services.ocr_service.pytesseract")
    def test_confidence_calculation(self, mock_pytesseract, tmp_path):
        from app.services.ocr_service import OCRService

        mock_pytesseract.image_to_string.return_value = "Hello"
        mock_pytesseract.image_to_data.return_value = {
            "conf": ["-1", "95", "98", "-1"]
        }

        service = OCRService(preprocess=False)
        test_img = _make_test_png(tmp_path)

        result = service.extract_text(test_img)
        assert result.confidence is not None
        assert result.confidence > 0

    @patch("app.services.ocr_service.pytesseract")
    def test_empty_image(self, mock_pytesseract, tmp_path):
        from app.services.ocr_service import OCRService

        mock_pytesseract.image_to_string.return_value = ""
        mock_pytesseract.image_to_data.return_value = {"conf": ["-1"]}

        service = OCRService(preprocess=False)
        test_img = _make_test_png(tmp_path)

        result = service.extract_text(test_img)
        assert result.raw_text == ""
        assert result.success is True

    @patch("app.services.ocr_service.pytesseract")
    def test_tesseract_not_found(self, mock_pytesseract, tmp_path):
        from app.services.ocr_service import OCRService

        mock_pytesseract.TesseractNotFoundError = Exception
        mock_pytesseract.image_to_string.side_effect = Exception("tesseract not found")

        service = OCRService(preprocess=False)
        test_img = _make_test_png(tmp_path)

        result = service.extract_text(test_img)
        assert result.success is False
        assert result.error is not None

    def test_file_not_found(self):
        from app.services.ocr_service import OCRService

        service = OCRService()
        result = service.extract_text("/nonexistent/path/to/image.png")
        assert result.success is False
        assert "not found" in result.error.lower()

    def test_not_a_file(self, tmp_path):
        from app.services.ocr_service import OCRService

        service = OCRService()
        directory = tmp_path / "directory"
        directory.mkdir()

        result = service.extract_text(directory)
        assert result.success is False

    @patch("app.services.ocr_service.pytesseract")
    def test_post_processing_called(self, mock_pytesseract, tmp_path):
        from app.services.ocr_service import OCRService

        mock_pytesseract.image_to_string.return_value = "  Hello   World  "
        mock_pytesseract.image_to_data.return_value = {"conf": ["95"]}

        service = OCRService(preprocess=False)
        test_img = _make_test_png(tmp_path)

        result = service.extract_text(test_img)
        assert result.cleaned_text == "Hello   World"


class TestExtractTextConvenience:

    @patch("app.services.ocr_service.pytesseract")
    def test_convenience_function(self, mock_pytesseract, tmp_path):
        from app.services.ocr_service import extract_text

        mock_pytesseract.image_to_string.return_value = "Test"
        mock_pytesseract.image_to_data.return_value = {"conf": ["95"]}

        test_img = _make_test_png(tmp_path)

        result = extract_text(test_img)
        assert result.raw_text == "Test"
