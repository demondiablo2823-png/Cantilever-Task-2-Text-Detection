import pytest


class TestCleanOcrText:
    def test_strips_whitespace(self):
        from app.utils.helpers import clean_ocr_text
        assert clean_ocr_text("  Hello World  ") == "Hello World"

    def test_collapses_blank_lines(self):
        from app.utils.helpers import clean_ocr_text
        result = clean_ocr_text("Line1\n\n\n\nLine2")
        assert "\n\n\n" not in result
        assert "Line1" in result and "Line2" in result

    def test_empty_string(self):
        from app.utils.helpers import clean_ocr_text
        assert clean_ocr_text("") == ""

    def test_only_whitespace(self):
        from app.utils.helpers import clean_ocr_text
        assert clean_ocr_text("   \n\n   ") == ""


class TestTruncateText:
    def test_within_limit(self):
        from app.utils.helpers import truncate_text
        text = "Hello, World!"
        assert truncate_text(text, max_chars=100) == text

    def test_exceeds_limit(self):
        from app.utils.helpers import truncate_text
        result = truncate_text("A" * 200, max_chars=50)
        assert len(result) == 51


class TestWordCount:
    def test_normal_text(self):
        from app.utils.helpers import word_count
        assert word_count("Hello beautiful world") == 3

    def test_empty_string(self):
        from app.utils.helpers import word_count
        assert word_count("") == 0
        assert word_count("   ") == 0


class TestGenerateUniqueId:
    def test_with_prefix(self):
        from app.utils.helpers import generate_unique_id
        uid = generate_unique_id("img_")
        assert uid.startswith("img_")

    def test_uniqueness(self):
        from app.utils.helpers import generate_unique_id
        assert generate_unique_id() != generate_unique_id()


class TestGetFileExtension:
    def test_standard_extensions(self):
        from app.utils.helpers import get_file_extension
        assert get_file_extension("scan.PNG") == "png"
        assert get_file_extension("archive.tar.gz") == "gz"

    def test_no_extension(self):
        from app.utils.helpers import get_file_extension
        assert get_file_extension("nodot") == ""


class TestHumanReadableSize:
    def test_bytes(self):
        from app.utils.helpers import human_readable_size
        result = human_readable_size(512)
        assert "B" in result

    def test_megabytes(self):
        from app.utils.helpers import human_readable_size
        result = human_readable_size(2 * 1024 * 1024)
        assert "MB" in result

    def test_gigabytes(self):
        from app.utils.helpers import human_readable_size
        result = human_readable_size(2 * 1024 * 1024 * 1024)
        assert "GB" in result


class TestUtcnowIso:
    def test_returns_valid_iso_string(self):
        from app.utils.helpers import utcnow_iso
        result = utcnow_iso()
        assert result.startswith("2")
        assert "T" in result
        assert "+" in result or "Z" in result
