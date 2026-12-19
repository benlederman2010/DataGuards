
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from database import Base
from models import VaultUser, VaultFile, FilePermission
import file_operations
from folder_utils import normalize_path


@pytest.fixture
def setup_db(tmp_path, monkeypatch):
    # יצירת מסד נתונים זמני לבדיקות
    db_path = tmp_path / "test_vault.db"
    engine = create_engine("sqlite:///" + db_path.as_posix())

    # הפעלת בדיקת מפתחות זרים
    @event.listens_for(engine, "connect")
    def enable_fk(dbapi_connection, connection_record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)

    TestSessionLocal = sessionmaker(bind=engine)

    # החלפת החיבור למסד הנתונים הזמני
    monkeypatch.setattr(
        file_operations, "SessionLocal", TestSessionLocal
    )

    # יצירת שני משתמשים לצורך הבדיקות
    session = TestSessionLocal()

    owner = VaultUser(
        username="owner_user",
        password_hash="test_hash"
    )

    other_user = VaultUser(
        username="other_user",
        password_hash="test_hash"
    )

    session.add_all([owner, other_user])
    session.commit()

    owner_id = owner.id
    other_user_id = other_user.id

    session.close()

    yield TestSessionLocal, owner_id, other_user_id

    Base.metadata.drop_all(engine)
    engine.dispose()


def test_upload_and_download(setup_db):
    _, owner_id, _ = setup_db

    content = b"Hello Secure Vault!"

    file_id = file_operations.upload_file(
        owner_id, "test.txt", content
    )

    downloaded = file_operations.download_file(
        file_id, owner_id
    )

    assert downloaded == content


def test_download_blocked_without_permission(setup_db):
    _, owner_id, other_user_id = setup_db

    file_id = file_operations.upload_file(
        owner_id, "private.txt", b"Secret content"
    )

    with pytest.raises(PermissionError):
        file_operations.download_file(
            file_id, other_user_id
        )


def test_download_allowed_with_permission(setup_db):
    TestSessionLocal, owner_id, other_user_id = setup_db

    content = b"Shared file content"

    file_id = file_operations.upload_file(
        owner_id, "shared.txt", content
    )

    session = TestSessionLocal()

    permission = FilePermission(
        file_id=file_id,
        user_id=other_user_id,
        can_view=True,
        can_download=True,
        can_edit=False,
        can_delete=False
    )

    session.add(permission)
    session.commit()
    session.close()

    downloaded = file_operations.download_file(
        file_id, other_user_id
    )

    assert downloaded == content


def test_upload_saves_correct_size(setup_db):
    TestSessionLocal, owner_id, _ = setup_db

    content = b"Testing file size"

    file_id = file_operations.upload_file(
        owner_id, "size.txt", content
    )

    session = TestSessionLocal()
    file = session.get(VaultFile, file_id)

    assert file.size_bytes == len(content)
    assert file.content == content

    session.close()


def test_rename_file(setup_db):
    TestSessionLocal, owner_id, _ = setup_db

    file_id = file_operations.upload_file(
        owner_id, "old.txt", b"hello"
    )

    file_operations.rename_file(file_id, "new.txt")

    session = TestSessionLocal()
    file = session.get(VaultFile, file_id)

    assert file.original_name == "new.txt"

    session.close()


def test_move_file(setup_db):
    TestSessionLocal, owner_id, _ = setup_db

    file_id = file_operations.upload_file(
        owner_id, "test.txt", b"hello"
    )

    file_operations.move_file(
        file_id, "/pictures/holiday/"
    )

    session = TestSessionLocal()
    file = session.get(VaultFile, file_id)

    assert file.folder_path == "/pictures/holiday/"

    session.close()


def test_delete_file(setup_db):
    TestSessionLocal, owner_id, _ = setup_db

    file_id = file_operations.upload_file(
        owner_id, "delete.txt", b"hello"
    )

    file_operations.delete_file(file_id)

    session = TestSessionLocal()
    file = session.get(VaultFile, file_id)

    assert file is None

    session.close()


def test_upload_rejects_empty_file(setup_db):
    _, owner_id, _ = setup_db

    with pytest.raises(ValueError):
        file_operations.upload_file(
            owner_id, "empty.txt", b""
        )


def test_upload_rejects_large_file(setup_db):
    _, owner_id, _ = setup_db

    large_content = b"a" * (5 * 1024 * 1024 + 1)

    with pytest.raises(ValueError):
        file_operations.upload_file(
            owner_id, "large.txt", large_content
        )


def test_upload_rejects_non_bytes(setup_db):
    _, owner_id, _ = setup_db

    with pytest.raises(TypeError):
        file_operations.upload_file(
            owner_id, "wrong.txt", "this is not bytes"
        )


def test_normalize_path():
    assert normalize_path("לימודים//פייתון") == "/לימודים/פייתון/"
    assert normalize_path("/תמונות//חופשה/") == "/תמונות/חופשה/"
    assert normalize_path("/") == "/"


def test_normalize_path_rejects_invalid_path():
    with pytest.raises(ValueError):
        normalize_path("לימודים/../סודות")
