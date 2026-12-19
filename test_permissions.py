"""בדיקות משתמשים, הרשאות, אילוצים ושאילתות על מסד זמני."""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

from database import Base
from models import VaultFile, FilePermission, VaultUser
import user_operations as users
import permission_operations as permissions
import file_operations as files
import queries


@pytest.fixture
def vault(tmp_path, monkeypatch):
    """מכין מסד בדיקות זמני עם מפתחות זרים פעילים."""
    engine = create_engine("sqlite:///" + (tmp_path / "test.db").as_posix())

    @event.listens_for(engine, "connect")
    def enable_fk(connection, record):
        """מפעיל אכיפת מפתחות זרים בכל חיבור SQLite."""
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    for module in (users, permissions, files, queries):
        monkeypatch.setattr(module, "SessionLocal", factory)
    yield factory
    engine.dispose()


@pytest.fixture
def sample(vault):
    """יוצר בעלים, משתמש נוסף וקובץ לצורך הבדיקה."""
    owner = users.create_user("owner", "owner-test-password")
    guest = users.create_user("guest", "guest-test-password")
    file_id = files.upload_file(owner, "sample.txt", b"sample")
    return owner, guest, file_id


def test_password_and_duplicate(vault):
    """בודק אימות סיסמה ומניעת שם משתמש כפול."""
    uid = users.create_user("alice", "test-password")
    assert users.authenticate("alice", "test-password") == uid
    assert users.authenticate("alice", "wrong") is None
    with pytest.raises(ValueError):
        users.create_user("alice", "another-password")
    with vault() as session:
        assert session.get(VaultUser, uid).password_hash != "test-password"


def test_permission_rules(sample):
    """בודק מתן הרשאות, חסימת גישה וכפילות הרשאות."""
    owner, guest, fid = sample
    with pytest.raises(PermissionError):
        files.download_file(fid, guest)
    with pytest.raises(PermissionError):
        permissions.grant_permission(guest, fid, owner, can_download=True)
    permissions.grant_permission(owner, fid, guest, can_view=True, can_download=True)
    assert files.download_file(fid, guest) == b"sample"
    with pytest.raises(PermissionError):
        files.rename_file(fid, "changed.txt", guest)
    with pytest.raises(PermissionError):
        files.delete_file(fid, guest)
    with pytest.raises(ValueError):
        permissions.grant_permission(owner, fid, guest, can_download=True)


def test_edit_delete_and_cascade(vault, sample):
    """בודק עריכה, העברה ומחיקת הרשאות עם הקובץ."""
    owner, guest, fid = sample
    permissions.grant_permission(owner, fid, guest, can_edit=True, can_delete=True)
    assert files.rename_file(fid, "changed.txt", guest)
    assert files.move_file(fid, "/school/", guest)
    assert files.delete_file(fid, guest)
    with vault() as session:
        assert session.get(VaultFile, fid) is None
        assert session.query(FilePermission).filter_by(file_id=fid).count() == 0


def test_inactive_and_missing_users(vault, sample):
    """בודק חסימת משתמש לא פעיל או חסר."""
    owner, guest, fid = sample
    permissions.grant_permission(owner, fid, guest, can_download=True)
    with vault.begin() as session:
        session.get(VaultUser, guest).is_active = False
    with pytest.raises(PermissionError):
        files.download_file(fid, guest)
    with pytest.raises(PermissionError):
        permissions.grant_permission(owner, fid, 999999, can_view=True)


def test_database_constraints(vault, sample):
    """בודק אכיפת מפתח זר וביטול טרנזקציה שנכשלה."""
    owner, guest, fid = sample
    with vault() as session:
        session.add(FilePermission(file_id=999999, user_id=guest))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        assert session.get(VaultFile, fid) is not None


def test_metadata_queries(vault, sample):
    """בודק את תוצאות שש שאילתות הקריאה."""
    owner, guest, fid = sample
    permissions.grant_permission(owner, fid, guest, can_view=True, can_download=True)
    assert len(queries.active_users()) == 2
    assert queries.owner_files(owner)[0].id == fid
    assert queries.files_in_folder("/")[0].id == fid
    assert queries.download_users(fid, owner)[0].id == guest
    assert queries.viewable_files(guest)[0].id == fid
    assert dict((row.id, row[2]) for row in queries.file_counts()) == {owner: 1, guest: 0}
    with pytest.raises(PermissionError):
        queries.download_users(fid, guest)


def test_queries_do_not_load_blob(vault, sample):
    """מוודא ששאילתות הרשימה אינן שולפות את תוכן הקבצים."""
    owner, guest, fid = sample
    permissions.grant_permission(owner, fid, guest, can_view=True, can_download=True)
    statements = []
    engine = vault.kw["bind"]
    def record(conn, cursor, statement, parameters, context, executemany):
        """שומר את פקודת SQL כדי לבדוק שלא נשלף תוכן הקובץ."""
        statements.append(statement.lower())
    event.listen(engine, "before_cursor_execute", record)
    try:
        queries.active_users()
        queries.owner_files(owner)
        queries.files_in_folder("/")
        queries.download_users(fid, owner)
        queries.viewable_files(guest)
        queries.file_counts()
    finally:
        event.remove(engine, "before_cursor_execute", record)
    assert statements
    assert all("files.content" not in statement for statement in statements)


def test_exact_size_limit(sample):
    """בודק שקובץ בגודל המקסימלי נשמר ונשלף."""
    owner, _, _ = sample
    data = b"x" * files.MAX_FILE_SIZE
    fid = files.upload_file(owner, "limit.bin", data)
    assert files.download_file(fid, owner) == data

def test_foreign_keys_unique_and_rollback(vault, sample):
    """בודק מפתחות זרים, ייחודיות וביטול לאחר שגיאה."""
    from sqlalchemy import text
    owner, guest, fid = sample
    with vault() as session:
        assert session.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        session.add(FilePermission(file_id=fid, user_id=guest, can_view=True))
        session.commit()
        session.add(FilePermission(file_id=fid, user_id=guest, can_download=True))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        assert session.query(FilePermission).filter_by(file_id=fid, user_id=guest).count() == 1
        session.add(FilePermission(file_id=999999, user_id=owner))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        assert session.get(VaultFile, fid) is not None


def test_create_all_preserves_data(vault, sample):
    """מוודא שיצירת טבלאות חוזרת אינה מוחקת נתונים."""
    owner, guest, fid = sample
    engine = vault.kw["bind"]
    Base.metadata.create_all(engine)
    Base.metadata.create_all(engine)
    with vault() as session:
        assert session.get(VaultUser, owner) is not None
        assert session.get(VaultFile, fid).content == b"sample"
