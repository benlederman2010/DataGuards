
import pytest
import hashlib
from unittest.mock import MagicMock

import file_service
from file_service import FileService


@pytest.fixture
def service(monkeypatch):
    # יצירת Repository מדומה
    repository = MagicMock()

    # החלפת FileRepository האמיתי ב-Repository המדומה
    monkeypatch.setattr(
        file_service,
        "FileRepository",
        lambda: repository
    )

    return FileService(), repository


# בדיקה 1: העלאת קובץ תקינה
def test_upload_file_success(service):
    file_service_obj, repository = service

    repository.upload_file.return_value = 1

    file_id = file_service_obj.upload_file(
        1, "test.txt", b"Hello"
    )

    assert file_id == 1
    repository.upload_file.assert_called_once_with(
        1, "test.txt", b"Hello", "/"
    )


# בדיקה 2: אי אפשר להעלות קובץ ללא משתמש מחובר
def test_upload_without_login(service):
    file_service_obj, repository = service

    with pytest.raises(PermissionError):
        file_service_obj.upload_file(
            None, "test.txt", b"Hello"
        )

    repository.upload_file.assert_not_called()


# בדיקה 3: אי אפשר להעלות קובץ ריק
def test_upload_empty_file(service):
    file_service_obj, repository = service

    with pytest.raises(ValueError):
        file_service_obj.upload_file(
            1, "test.txt", b""
        )

    repository.upload_file.assert_not_called()


# בדיקה 4: אי אפשר להעלות קובץ גדול מדי
def test_upload_file_too_large(service):
    file_service_obj, repository = service

    large_content = b"A" * (5 * 1024 * 1024 + 1)

    with pytest.raises(ValueError):
        file_service_obj.upload_file(
            1, "large.txt", large_content
        )

    repository.upload_file.assert_not_called()


# בדיקה 5: אי אפשר להעלות תוכן שאינו bytes
def test_upload_invalid_content(service):
    file_service_obj, repository = service

    with pytest.raises(ValueError):
        file_service_obj.upload_file(
            1, "test.txt", "Hello"
        )

    repository.upload_file.assert_not_called()


# בדיקה 6: הגודל שהוצהר חייב להתאים לגודל האמיתי
def test_upload_invalid_declared_size(service):
    file_service_obj, repository = service

    with pytest.raises(ValueError):
        file_service_obj.upload_file(
            1, "test.txt", b"Hello", declared_size=10
        )

    repository.upload_file.assert_not_called()


# בדיקה 7: הצגת הקבצים של המשתמש
def test_get_my_files(service):
    file_service_obj, repository = service

    expected_files = [
        {"id": 1, "original_name": "test.txt"}
    ]

    repository.get_my_files.return_value = expected_files

    files = file_service_obj.get_my_files(1)

    assert files == expected_files
    repository.get_my_files.assert_called_once_with(1)


# בדיקה 8: הורדת קובץ תקינה
def test_download_file_success(service):
    file_service_obj, repository = service

    repository.get_file_by_id.return_value = {
        "owner_id": 1
    }

    repository.get_file_content.return_value = b"Hello"

    content = file_service_obj.download_file(1, 5)

    assert content == b"Hello"
    repository.get_file_content.assert_called_once_with(5)


# בדיקה 9: משתמש לא יכול להוריד קובץ של משתמש אחר
def test_download_file_unauthorized(service):
    file_service_obj, repository = service

    repository.get_file_by_id.return_value = {
        "owner_id": 2
    }

    with pytest.raises(PermissionError):
        file_service_obj.download_file(1, 5)

    repository.get_file_content.assert_not_called()


# בדיקה 10: אי אפשר להוריד קובץ שלא קיים
def test_download_file_not_found(service):
    file_service_obj, repository = service

    repository.get_file_by_id.return_value = None

    with pytest.raises(FileNotFoundError):
        file_service_obj.download_file(1, 5)

    repository.get_file_content.assert_not_called()


# בדיקה 11: שינוי שם קובץ
def test_rename_file_success(service):
    file_service_obj, repository = service

    repository.get_file_by_id.return_value = {
        "owner_id": 1
    }

    repository.rename_file.return_value = True

    result = file_service_obj.rename_file(
        1, 5, "new_name.txt"
    )

    assert result is True
    repository.rename_file.assert_called_once_with(
        5, "new_name.txt"
    )


# בדיקה 12: אי אפשר לשנות שם לקובץ של משתמש אחר
def test_rename_file_unauthorized(service):
    file_service_obj, repository = service

    repository.get_file_by_id.return_value = {
        "owner_id": 2
    }

    with pytest.raises(PermissionError):
        file_service_obj.rename_file(
            1, 5, "new_name.txt"
        )

    repository.rename_file.assert_not_called()


# בדיקה 13: מחיקת קובץ
def test_delete_file_success(service):
    file_service_obj, repository = service

    repository.get_file_by_id.return_value = {
        "owner_id": 1
    }

    repository.delete_file.return_value = True

    result = file_service_obj.delete_file(1, 5)

    assert result is True
    repository.delete_file.assert_called_once_with(5)


# בדיקה 14: אי אפשר למחוק קובץ של משתמש אחר
def test_delete_file_unauthorized(service):
    file_service_obj, repository = service

    repository.get_file_by_id.return_value = {
        "owner_id": 2
    }

    with pytest.raises(PermissionError):
        file_service_obj.delete_file(1, 5)

    repository.delete_file.assert_not_called()


# בדיקה 15: תקינות התוכן באמצעות SHA-256
def test_download_file_sha256(service):
    file_service_obj, repository = service

    original_content = b"Hello from my secure vault!"

    repository.get_file_by_id.return_value = {
        "owner_id": 1
    }

    repository.get_file_content.return_value = original_content

    downloaded_content = file_service_obj.download_file(1, 5)

    original_hash = hashlib.sha256(original_content).hexdigest()
    downloaded_hash = hashlib.sha256(downloaded_content).hexdigest()

    assert original_hash == downloaded_hash


# בדיקה 16: הצגת קבצים לא טוענת את תוכן ה-BLOB
def test_get_my_files_does_not_load_blob(service):
    file_service_obj, repository = service

    repository.get_my_files.return_value = [
        {
            "file_id": 1,
            "original_name": "test.txt",
            "folder_path": "/",
            "size_bytes": 5
        }
    ]

    files = file_service_obj.get_my_files(1)

    assert len(files) == 1

    # מוודאים שלא התבצעה טעינה של תוכן הקובץ
    repository.get_file_content.assert_not_called()


# בדיקה 17: אפשר להעלות קובץ בגודל המקסימלי
def test_upload_file_max_size(service):
    file_service_obj, repository = service

    max_content = b"A" * (5 * 1024 * 1024)

    repository.upload_file.return_value = 10

    file_id = file_service_obj.upload_file(
        1,
        "max_file.txt",
        max_content
    )

    assert file_id == 10

    repository.upload_file.assert_called_once()


# בדיקה 18: אי אפשר להעלות קובץ עם שם לא תקין
def test_upload_file_invalid_filename(service):
    file_service_obj, repository = service

    with pytest.raises(ValueError, match="INVALID_FILENAME"):
        file_service_obj.upload_file(
            1, "", b"Hello"
        )

    with pytest.raises(ValueError, match="INVALID_FILENAME"):
        file_service_obj.upload_file(
            1, "folder/file.txt", b"Hello"
        )

    repository.upload_file.assert_not_called()
