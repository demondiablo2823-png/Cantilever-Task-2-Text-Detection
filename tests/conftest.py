import base64
import pytest


@pytest.fixture()
def app():
    import os
    from pathlib import Path
    os.chdir(Path(__file__).parent.parent)
    from app import create_app
    app = create_app("testing")
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def sample_image_bytes():
    png_b64 = (
        "iVBORw0KGgoAAAANSUhEUgAAAGQAAABkCAIAAAD/gAIDAAAA6ElEQVR4nO3QwQ3AIBDAsNL9dz5WIC+EZE8QZc3Mx5n/dsBLzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCswKzArMCjbP8QPFyqa8aAAAAABJRU5ErkJggg=="
    )
    return base64.b64decode(png_b64)


@pytest.fixture()
def mock_ocr_result(monkeypatch):
    from app.services.ocr_service import OCRResult, OCRService

    def mock_extract(self, image_path):
        return OCRResult(
            raw_text="Hello World! Extracted text. Second line.",
            cleaned_text="Hello World! Extracted text. Second line.",
            confidence=98.5,
            engine="tesseract",
            metadata={
                "word_count": 5,
                "char_count": 33,
                "lang": "eng",
                "config": "--psm 3 --oem 1",
                "filename": "test.png",
                "success": True,
            },
        )

    monkeypatch.setattr(OCRService, "extract_text", mock_extract)
    return mock_extract


@pytest.fixture()
def mock_ocr_result_empty(monkeypatch):
    from app.services.ocr_service import OCRResult, OCRService

    def mock_extract(self, image_path):
        return OCRResult(
            raw_text="",
            cleaned_text="",
            confidence=None,
            engine="tesseract",
            metadata={"word_count": 0, "char_count": 0, "filename": "empty.png"},
        )

    monkeypatch.setattr(OCRService, "extract_text", mock_extract)
    return mock_extract


@pytest.fixture()
def mock_ocr_result_failure(monkeypatch):
    from app.services.ocr_service import OCRResult, OCRService

    def mock_extract(self, image_path):
        return OCRResult(
            raw_text="",
            cleaned_text="",
            confidence=None,
            error="Tesseract not found. Install with: sudo apt install tesseract-ocr",
        )

    monkeypatch.setattr(OCRService, "extract_text", mock_extract)
    return mock_extract
