import pytest


class TestImageProcessorInit:
    def test_default_flags(self):
        from app.services.image_processing import ImageProcessor
        processor = ImageProcessor()
        assert processor.grayscale is True
        assert processor.denoise is False
        assert processor.threshold is True
        assert processor.deskew is False
        assert processor.upscale is True

    def test_custom_flags(self):
        from app.services.image_processing import ImageProcessor
        processor = ImageProcessor(grayscale=False, denoise=True, deskew=True)
        assert processor.grayscale is False
        assert processor.denoise is True
        assert processor.deskew is True

    def test_upscale_threshold(self):
        from app.services.image_processing import ImageProcessor
        processor = ImageProcessor(min_dpi_width=800)
        assert processor.min_dpi_width == 800


class TestImageProcessorProcess:
    def test_missing_file_raises(self, tmp_path):
        from app.services.image_processing import ImageProcessor
        processor = ImageProcessor()
        with pytest.raises(FileNotFoundError):
            processor.process(tmp_path / "nonexistent.png")

    def test_returns_original_if_opencv_missing(self, tmp_path):
        import sys
        from unittest.mock import patch
        from PIL import Image
        from app.services.image_processing import ImageProcessor

        img_path = tmp_path / "test.png"
        img = Image.new("RGB", (100, 100), color="white")
        img.save(img_path)

        with patch.dict(sys.modules, {"cv2": None}):
            processor = ImageProcessor()
            with patch("builtins.__import__", side_effect=ImportError("No module named cv2")):
                result = processor.process(img_path)

        assert result == img_path

    def test_process_creates_temp_file(self, tmp_path):
        import numpy as np
        from PIL import Image
        from app.services.image_processing import ImageProcessor

        img_path = tmp_path / "test.jpg"
        img = Image.new("RGB", (10, 10), color="white")
        img.save(img_path)

        processor = ImageProcessor(grayscale=True, threshold=True)
        result = processor.process(img_path)

        assert result.exists()
        assert result != img_path

    def test_process_with_all_options(self, tmp_path):
        import numpy as np
        from PIL import Image
        from app.services.image_processing import ImageProcessor

        img_path = tmp_path / "test.png"
        img = Image.new("RGBA", (50, 50), color="white")
        img.save(img_path)

        processor = ImageProcessor(
            grayscale=True, denoise=False, threshold=True, deskew=False, upscale=True
        )
        result = processor.process(img_path)
        assert result.exists()
