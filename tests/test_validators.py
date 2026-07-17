import io
from unittest.mock import MagicMock, patch

import pytest


class TestIsAllowedFile:

    def test_valid_extensions(self):
        from app.utils.validators import is_allowed_file

        for ext in ("png", "jpg", "jpeg", "bmp", "tiff", "webp"):
            assert is_allowed_file(f"scan.{ext}") is True

    def test_case_insensitive(self):
        from app.utils.validators import is_allowed_file

        assert is_allowed_file("scan.PNG") is True
        assert is_allowed_file("scan.JPG") is True

    def test_invalid_extensions(self):
        from app.utils.validators import is_allowed_file

        assert is_allowed_file("malware.exe") is False
        assert is_allowed_file("script.php") is False
        assert is_allowed_file("archive.zip") is False

    def test_no_extension(self):
        from app.utils.validators import is_allowed_file

        assert is_allowed_file("nodotfile") is False
        assert is_allowed_file("") is False


class TestIsFileSizeOk:

    def test_within_limit(self):
        from app.utils.validators import is_file_size_ok

        assert is_file_size_ok(1024, max_bytes=16 * 1024 * 1024) is True

    def test_exceeds_limit(self):
        from app.utils.validators import is_file_size_ok

        assert is_file_size_ok(20 * 1024 * 1024, max_bytes=16 * 1024 * 1024) is False

    def test_zero_bytes(self):
        from app.utils.validators import is_file_size_ok

        assert is_file_size_ok(0) is False

    def test_exactly_at_limit(self):
        from app.utils.validators import is_file_size_ok

        assert is_file_size_ok(100, 100) is True

    def test_negative_size(self):
        from app.utils.validators import is_file_size_ok

        assert is_file_size_ok(-1, 100) is False


class TestGetMimeType:

    def test_png_mime_type(self, tmp_path):
        from PIL import Image
        from app.utils.validators import get_mime_type

        f = tmp_path / "test.png"
        Image.new("RGB", (1, 1), "white").save(f, "PNG")
        result = get_mime_type(f)
        assert result is not None
        assert "image" in result.lower()

    def test_jpg_mime_type(self, tmp_path):
        from PIL import Image
        from app.utils.validators import get_mime_type

        f = tmp_path / "test.jpg"
        Image.new("RGB", (1, 1), "white").save(f, "JPEG")
        result = get_mime_type(f)
        assert result is not None
        assert "image" in result.lower()

    def test_nonexistent_returns_none(self, tmp_path):
        from app.utils.validators import get_mime_type

        result = get_mime_type(tmp_path / "missing.png")
        assert result is None


class TestIsAllowedMimeType:

    def test_allowed_png(self, tmp_path):
        from PIL import Image
        from app.utils.validators import is_allowed_mime_type

        f = tmp_path / "test.png"
        Image.new("RGB", (1, 1), "white").save(f, "PNG")
        assert is_allowed_mime_type(f) is True

    def test_allowed_jpeg(self, tmp_path):
        from PIL import Image
        from app.utils.validators import is_allowed_mime_type

        f = tmp_path / "test.jpg"
        Image.new("RGB", (1, 1), "white").save(f, "JPEG")
        assert is_allowed_mime_type(f) is True

    def test_disallowed_mime_types(self, tmp_path):
        from app.utils.validators import is_allowed_mime_type

        f = tmp_path / "test.txt"
        f.write_text("hello")
        assert is_allowed_mime_type(f) is False


class TestValidateUpload:

    def test_valid(self):
        from app.utils.validators import validate_upload

        ok, msg = validate_upload("scan.jpg", file_size_bytes=512_000)
        assert ok is True
        assert msg == ""

    def test_bad_extension(self):
        from app.utils.validators import validate_upload

        ok, msg = validate_upload("malware.exe", file_size_bytes=512_000)
        assert ok is False
        assert "extension" in msg.lower()

    def test_too_large(self):
        from app.utils.validators import validate_upload

        ok, msg = validate_upload("scan.jpg", file_size_bytes=20 * 1024 * 1024)
        assert ok is False
        assert "exceeds" in msg.lower() or "size" in msg.lower()

    def test_zero_byte_file(self):
        from app.utils.validators import validate_upload

        ok, msg = validate_upload("scan.jpg", file_size_bytes=0)
        assert ok is False

    @patch("app.utils.validators.is_image_readable")
    @patch("app.utils.validators.is_allowed_mime_type")
    def test_with_file_path_image_corrupt(self, mock_mime, mock_readable):
        from app.utils.validators import validate_upload

        mock_mime.return_value = True
        mock_readable.return_value = (False, "Image appears to be corrupted.")

        ok, msg = validate_upload("scan.jpg", file_size_bytes=512_000, file_path="/path/to/test.jpg")
        assert ok is False
        assert "corrupt" in msg.lower()


class TestIsImageReadable:

    def test_valid_jpg(self, tmp_path):
        from app.utils.validators import is_image_readable

        from PIL import Image

        test_img = tmp_path / "valid.jpg"
        img = Image.new("RGB", (1, 1), color="white")
        img.save(test_img, "JPEG")

        readable, msg = is_image_readable(test_img)
        assert readable is True
        assert msg == ""

    def test_corrupt_file(self, tmp_path):
        from app.utils.validators import is_image_readable

        test_file = tmp_path / "corrupt.jpg"
        test_file.write_text("this is not an image")

        readable, msg = is_image_readable(test_file)
        assert readable is False
        assert "corrupt" in msg.lower() or "invalid" in msg.lower()

    def test_nonexistent_file(self, tmp_path):
        from app.utils.validators import is_image_readable

        nonexistent = tmp_path / "nonexistent.png"
        readable, msg = is_image_readable(nonexistent)
        assert readable is False
