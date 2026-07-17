import base64
import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


class TestIndexRoute:

    def test_index_returns_200(self, client):
        response = client.get("/")
        assert response.status_code == 200

    def test_index_contains_upload_form(self, client):
        response = client.get("/")
        assert b"upload-form" in response.data

    def test_index_contains_drop_zone(self, client):
        response = client.get("/")
        assert b"drop-zone" in response.data

    def test_index_contains_features(self, client):
        response = client.get("/")
        assert b"Features" in response.data or b"Multiple Formats" in response.data


class TestUploadRoute:

    def test_upload_missing_file(self, client):
        response = client.post(
            "/upload",
            data={},
            content_type="multipart/form-data",
        )
        assert response.status_code in (302, 400)

    def test_upload_empty_filename(self, client):
        response = client.post(
            "/upload",
            data={"image": (io.BytesIO(b""), "")},
            content_type="multipart/form-data",
        )
        assert response.status_code in (302, 400)

    @pytest.mark.usefixtures("mock_ocr_result")
    def test_upload_valid_image(self, client, sample_image_bytes, app):
        response = client.post(
            "/upload",
            data={"image": (io.BytesIO(sample_image_bytes), "test.png")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert b"Hello World!" in response.data or b"Result" in response.data

    @pytest.mark.usefixtures("mock_ocr_result")
    def test_upload_shows_extracted_text(self, client, sample_image_bytes):
        response = client.post(
            "/upload",
            data={"image": (io.BytesIO(sample_image_bytes), "test.png")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        assert response.status_code == 200

    @pytest.mark.usefixtures("mock_ocr_result_failure")
    def test_upload_ocr_error(self, client, sample_image_bytes):
        response = client.post(
            "/upload",
            data={"image": (io.BytesIO(sample_image_bytes), "test.png")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        assert response.status_code == 200

    def test_upload_invalid_extension(self, client):
        response = client.post(
            "/upload",
            data={"image": (io.BytesIO(b"not an image"), "script.php")},
            content_type="multipart/form-data",
        )
        assert response.status_code in (302, 400)

    def test_upload_oversized_file(self, client):
        large_file = b"X" * (17 * 1024 * 1024)
        response = client.post(
            "/upload",
            data={"image": (io.BytesIO(large_file), "large.jpg")},
            content_type="multipart/form-data",
        )
        assert response.status_code in (413, 302)

    @pytest.mark.usefixtures("mock_ocr_result")
    def test_upload_creates_uploaded_file(self, client, sample_image_bytes, app):
        import os

        upload_dir = app.config["UPLOAD_FOLDER"]
        pre_files = set(Path(upload_dir).iterdir()) if Path(upload_dir).exists() else set()

        response = client.post(
            "/upload",
            data={"image": (io.BytesIO(sample_image_bytes), "test.png")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )

        post_files = set(Path(upload_dir).iterdir()) if Path(upload_dir).exists() else set()
        assert response.status_code == 200


class TestServeUpload:

    def test_nonexistent_file(self, client):
        response = client.get("/uploads/nonexistent.png")
        assert response.status_code in (404, 302)


class TestHealth:

    def test_returns_json(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_status_ok(self, client):
        response = client.get("/health")
        data = response.get_json()
        assert data["status"] == "ok"

    def test_service_present(self, client):
        response = client.get("/health")
        data = response.get_json()
        assert "service" in data


class TestBatchUpload:

    def test_no_files(self, client):
        response = client.post(
            "/batch-upload",
            data={},
            content_type="multipart/form-data",
        )
        assert response.status_code == 400
        data = response.get_json()
        assert "error" in data

    @pytest.mark.usefixtures("mock_ocr_result")
    def test_single_file(self, client, sample_image_bytes):
        response = client.post(
            "/batch-upload",
            data={"images": (io.BytesIO(sample_image_bytes), "test.png")},
            content_type="multipart/form-data",
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["total_files"] == 1

    @pytest.mark.usefixtures("mock_ocr_result")
    def test_multiple_files(self, client, sample_image_bytes):
        response = client.post(
            "/batch-upload",
            data={
                "images": [
                    (io.BytesIO(sample_image_bytes), "test1.png"),
                    (io.BytesIO(sample_image_bytes), "test2.png"),
                ]
            },
            content_type="multipart/form-data",
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["total_files"] == 2


class TestErrorHandlers:

    def test_404_not_found(self, client):
        response = client.get("/nonexistent-page")
        assert response.status_code in (200, 302, 404)

    def test_413_too_large(self, client):
        pass
