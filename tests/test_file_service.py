import io
import pytest
from werkzeug.datastructures import FileStorage


class TestFileServiceInit:
    def test_upload_folder_created(self, tmp_path):
        from app.services.file_service import FileService
        upload_dir = tmp_path / "uploads"
        service = FileService(upload_folder=upload_dir)
        assert upload_dir.exists()

    def test_path_resolver(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        assert service.upload_folder == tmp_path.resolve()


class TestSaveUpload:
    def test_save_creates_file(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        file = FileStorage(io.BytesIO(b"test content"), filename="test.txt")
        saved_path = service.save_upload(file)
        assert saved_path.exists()

    def test_filename_has_timestamp(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        file = FileStorage(io.BytesIO(b"test"), filename="test.png")
        saved_path = service.save_upload(file)
        assert "_" in saved_path.name

    def test_empty_filename_raises_error(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        file = FileStorage(io.BytesIO(b"content"), filename="")
        with pytest.raises(ValueError, match="No file or empty filename"):
            service.save_upload(file)


class TestDeleteFile:
    def test_delete_existing_file(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        test_file = tmp_path / "test_delete.txt"
        test_file.write_text("content")
        result = service.delete_file(test_file)
        assert result is True
        assert not test_file.exists()

    def test_delete_nonexistent_file(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        nonexistent = tmp_path / "nonexistent.txt"
        result = service.delete_file(nonexistent)
        assert result is False

    def test_delete_outside_upload_folder_raises(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path / "uploads")
        outside_file = tmp_path / "sensitive.txt"
        outside_file.write_text("secret")
        with pytest.raises(ValueError, match="outside upload_folder"):
            service.delete_file(outside_file)


class TestListUploads:
    def test_empty_folder(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        assert service.list_uploads() == []

    def test_returns_sorted_files(self, tmp_path):
        from app.services.file_service import FileService
        (tmp_path / "aaa.txt").write_text("a")
        (tmp_path / "bbb.txt").write_text("b")
        (tmp_path / "ccc.txt").write_text("c")
        service = FileService(upload_folder=tmp_path)
        files = service.list_uploads()
        assert len(files) == 3
        assert [f.name for f in files] == ["aaa.txt", "bbb.txt", "ccc.txt"]


class TestGetFilePath:
    def test_existing_file(self, tmp_path):
        from app.services.file_service import FileService
        (tmp_path / "test.txt").write_text("content")
        service = FileService(upload_folder=tmp_path)
        result = service.get_file_path("test.txt")
        assert result.exists()

    def test_nonexistent_file_raises(self, tmp_path):
        from app.services.file_service import FileService
        service = FileService(upload_folder=tmp_path)
        with pytest.raises(FileNotFoundError):
            service.get_file_path("nonexistent.txt")
