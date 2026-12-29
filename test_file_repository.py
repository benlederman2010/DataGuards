
import hashlib
import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import file_repository
from file_repository import FileRepository

from database import Base
from models import VaultUser, VaultFile, FilePermission


@pytest.fixture
def repository(tmp_path, monkeypatch):
    # יצירת מסד נתונים זמני לבדיקות
    db_path = tmp_path / "test_vault.db"

    test_engine = create_engine(
        f"sqlite:///{db_path}",
        echo=False
    )

    # הפעלת Foreign Keys במסד הנתונים הזמני
    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")

    # יצירת הטבלאות
    Base.metadata.create_all(test_engine)

    # יצירת SessionLocal זמני
    TestSession = sessionmaker(bind=test_engine)

    # החלפת SessionLocal של ה-Repository
    monkeypatch.setattr(
        file_repository,
        "SessionLocal",
        TestSession
    )

    # יצירת משתמש לבדיקה
    with TestSession() as session:
        user = VaultUser(
            username="test_user",
            password_hash="test_hash"
        )

        session.add(user)
        session.commit()

        user_id = user.id

    yield FileRepository(), TestSession, user_id

    test_engine.dispose()


# בדיקה 1: העלאת קובץ למסד הנתונים
def test_upload_file(repository):
    repo, Session, user_id = repository

    content = b"Hello from my secure vault!"

    file_id = repo.upload_file(
        user_id,
        "test.txt",
        content,
        "/"
    )

    assert file_id is not None

    with Session() as session:
        saved_file = session.get(VaultFile, file_id)

        assert saved_file is not None
        assert saved_file.original_name == "test.txt"
        assert saved_file.owner_id == user_id
        assert saved_file.content == content
        assert saved_file.size_bytes == len(content)


# בדיקה 2: קבלת פרטי קובץ ללא טעינת התוכן
def test_get_file_by_id_without_blob(repository):
    repo, Session, user_id = repository

    file_id = repo.upload_file(
        user_id,
        "test.txt",
        b"Secret content",
        "/"
    )

    file_data = repo.get_file_by_id(file_id)

    assert file_data is not None
    assert file_data["id"] == file_id
    assert file_data["owner_id"] == user_id
    assert file_data["original_name"] == "test.txt"

    # התוכן לא אמור להופיע בפרטי הקובץ
    assert "content" not in file_data


# בדיקה 3: קבלת קובץ שלא קיים
def test_get_non_existing_file(repository):
    repo, Session, user_id = repository

    result = repo.get_file_by_id(9999)

    assert result is None


# בדיקה 4: הורדת תוכן הקובץ
def test_get_file_content(repository):
    repo, Session, user_id = repository

    original_content = b"Hello from my secure vault!"

    file_id = repo.upload_file(
        user_id,
        "test.txt",
        original_content,
        "/"
    )

    downloaded_content = repo.get_file_content(file_id)

    assert downloaded_content == original_content

    # בדיקת תקינות באמצעות SHA-256
    original_hash = hashlib.sha256(original_content).hexdigest()
    downloaded_hash = hashlib.sha256(downloaded_content).hexdigest()

    assert original_hash == downloaded_hash


# בדיקה 5: קבלת תוכן של קובץ שלא קיים
def test_get_content_of_non_existing_file(repository):
    repo, Session, user_id = repository

    result = repo.get_file_content(9999)

    assert result is None


# בדיקה 6: הצגת הקבצים של המשתמש
def test_get_my_files(repository):
    repo, Session, user_id = repository

    repo.upload_file(
        user_id,
        "first.txt",
        b"First file",
        "/"
    )

    repo.upload_file(
        user_id,
        "second.txt",
        b"Second file",
        "/"
    )

    files = repo.get_my_files(user_id)

    assert len(files) == 2

    filenames = [file["original_name"] for file in files]

    assert "first.txt" in filenames
    assert "second.txt" in filenames

    # מוודאים שהתוכן לא נכלל ברשימה
    for file in files:
        assert "content" not in file


# בדיקה 7: הצגת קבצים רק של המשתמש המתאים
def test_get_only_my_files(repository):
    repo, Session, user_id = repository

    with Session() as session:
        second_user = VaultUser(
            username="second_user",
            password_hash="second_hash"
        )

        session.add(second_user)
        session.commit()

        second_user_id = second_user.id

    repo.upload_file(
        user_id,
        "my_file.txt",
        b"My content",
        "/"
    )

    repo.upload_file(
        second_user_id,
        "other_file.txt",
        b"Other content",
        "/"
    )

    files = repo.get_my_files(user_id)

    assert len(files) == 1
    assert files[0]["original_name"] == "my_file.txt"


# בדיקה 8: שינוי שם של קובץ
def test_rename_file(repository):
    repo, Session, user_id = repository

    file_id = repo.upload_file(
        user_id,
        "old_name.txt",
        b"Hello",
        "/"
    )

    result = repo.rename_file(
        file_id,
        "new_name.txt"
    )

    assert result is True

    file_data = repo.get_file_by_id(file_id)

    assert file_data["original_name"] == "new_name.txt"


# בדיקה 9: שינוי שם של קובץ שלא קיים
def test_rename_non_existing_file(repository):
    repo, Session, user_id = repository

    result = repo.rename_file(
        9999,
        "new_name.txt"
    )

    assert result is False


# בדיקה 10: מחיקת קובץ
def test_delete_file(repository):
    repo, Session, user_id = repository

    file_id = repo.upload_file(
        user_id,
        "delete_me.txt",
        b"Delete this file",
        "/"
    )

    result = repo.delete_file(file_id)

    assert result is True

    assert repo.get_file_by_id(file_id) is None


# בדיקה 11: מחיקת קובץ שלא קיים
def test_delete_non_existing_file(repository):
    repo, Session, user_id = repository

    result = repo.delete_file(9999)

    assert result is False


# בדיקה 12: מחיקת הרשאות יחד עם מחיקת הקובץ
def test_delete_file_and_permissions(repository):
    repo, Session, user_id = repository

    file_id = repo.upload_file(
        user_id,
        "shared_file.txt",
        b"Shared content",
        "/"
    )

    with Session() as session:
        second_user = VaultUser(
            username="shared_user",
            password_hash="shared_hash"
        )

        session.add(second_user)
        session.commit()

        permission = FilePermission(
            file_id=file_id,
            user_id=second_user.id,
            can_view=True,
            can_download=True
        )

        session.add(permission)
        session.commit()

        permission_id = permission.id

    # מחיקת הקובץ
    result = repo.delete_file(file_id)

    assert result is True

    # בדיקה שגם ההרשאה נמחקה
    with Session() as session:
        deleted_permission = session.get(
            FilePermission,
            permission_id
        )

        deleted_file = session.get(
            VaultFile,
            file_id
        )

        assert deleted_file is None
        assert deleted_permission is None


# בדיקה 13: שמירת קובץ בגודל המקסימלי במסד הנתונים
def test_upload_max_size_file(repository):
    repo, Session, user_id = repository

    content = b"A" * (5 * 1024 * 1024)

    file_id = repo.upload_file(
        user_id,
        "max_file.txt",
        content,
        "/"
    )

    assert file_id is not None

    saved_content = repo.get_file_content(file_id)

    assert saved_content == content
    assert len(saved_content) == 5 * 1024 * 1024


# בדיקה 14: שינוי שם לא משנה את ה-ID או את תוכן הקובץ
def test_rename_preserves_file_id_and_content(repository):
    repo, Session, user_id = repository

    original_content = b"My important file"

    file_id = repo.upload_file(
        user_id,
        "old_name.txt",
        original_content,
        "/"
    )

    result = repo.rename_file(
        file_id,
        "new_name.txt"
    )

    assert result is True

    file_data = repo.get_file_by_id(file_id)
    saved_content = repo.get_file_content(file_id)

    assert file_data["id"] == file_id
    assert file_data["original_name"] == "new_name.txt"
    assert saved_content == original_content
