"""העלאה, הורדה, שינוי שם, העברה ומחיקה של קבצים במסד."""

from database import SessionLocal
from models import VaultFile
from folder_utils import normalize_path
from permission_operations import require_active_user, require_permission

MAX_FILE_SIZE = 5 * 1024 * 1024


def validate_file_size(content):
    """בודק שתוכן הקובץ אינו ריק ואינו גדול מ־5 MiB."""
    if len(content) == 0:
        raise ValueError("File cannot be empty")
    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File is too large")
    return True


def upload_file(owner_id, file_name, content, folder_path="/"):
    """שומר תוכן בינארי ומטא־דאטה ומחזיר מזהה קובץ."""
    if not isinstance(content, bytes):
        raise TypeError("File content must be bytes")
    validate_file_size(content)
    if not isinstance(file_name, str) or not file_name.strip() or len(file_name.strip()) > 255:
        raise ValueError("Invalid file name")
    folder_path = normalize_path(folder_path)
    if len(folder_path) > 500:
        raise ValueError("Folder path too long")
    with SessionLocal() as session:
        try:
            require_active_user(session, owner_id)
            item = VaultFile(owner_id=owner_id, original_name=file_name.strip(),
                             folder_path=folder_path, content=content, size_bytes=len(content))
            session.add(item)
            session.flush()
            file_id = item.id
            session.commit()
            return file_id
        except Exception:
            session.rollback()
            raise


def download_file(file_id, user_id):
    """מחזיר את בתי הקובץ לאחר בדיקת הרשאת הורדה."""
    with SessionLocal() as session:
        require_permission(session, user_id, file_id, "download")
        return session.query(VaultFile.content).filter_by(id=file_id).one()[0]


def rename_file(file_id, new_name, user_id):
    """משנה את שם הקובץ לאחר בדיקת הרשאת עריכה."""
    if not isinstance(new_name, str) or not new_name.strip() or len(new_name.strip()) > 255:
        raise ValueError("Invalid file name")
    with SessionLocal() as session:
        try:
            require_permission(session, user_id, file_id, "edit")
            item = session.get(VaultFile, file_id)
            item.original_name = new_name.strip()
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise


def move_file(file_id, new_folder_path, user_id):
    """מעדכן את נתיב התיקייה הלוגית לאחר בדיקת הרשאת עריכה."""
    path = normalize_path(new_folder_path)
    if len(path) > 500:
        raise ValueError("Folder path too long")
    with SessionLocal() as session:
        try:
            require_permission(session, user_id, file_id, "edit")
            session.get(VaultFile, file_id).folder_path = path
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise


def delete_file(file_id, user_id):
    """מוחק קובץ והרשאותיו לאחר בדיקת הרשאת מחיקה."""
    with SessionLocal() as session:
        try:
            require_permission(session, user_id, file_id, "delete")
            session.delete(session.get(VaultFile, file_id))
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
