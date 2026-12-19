
from database import SessionLocal
from models import VaultFile, FilePermission
from folder_utils import normalize_path


MAX_FILE_SIZE = 5 * 1024 * 1024


def validate_file_size(content):
    if len(content) == 0:
        raise ValueError("File cannot be empty")

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File is too large")

    return True


def upload_file(owner_id, file_name, content, folder_path="/"):
    if not isinstance(content, bytes):
        raise TypeError("File content must be bytes")

    validate_file_size(content)

    folder_path = normalize_path(folder_path)

    session = SessionLocal()

    try:
        new_file = VaultFile(
            owner_id=owner_id,
            original_name=file_name,
            folder_path=folder_path,
            content=content,
            size_bytes=len(content)
        )

        session.add(new_file)
        session.commit()

        return new_file.id

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def download_file(file_id, user_id):
    session = SessionLocal()

    try:
        file = session.query(VaultFile).filter_by(id=file_id).first()

        if file is None:
            raise ValueError("File not found")

        # בעל הקובץ תמיד רשאי להוריד אותו
        if file.owner_id == user_id:
            return file.content

        # בדיקה אם למשתמש יש הרשאת הורדה
        permission = session.query(FilePermission).filter_by(
            file_id=file_id,
            user_id=user_id,
            can_download=True
        ).first()

        if permission is None:
            raise PermissionError(
                "You do not have permission to download this file"
            )

        return file.content

    finally:
        session.close()


def rename_file(file_id, new_name):
    if not isinstance(new_name, str) or not new_name.strip():
        raise ValueError("File name cannot be empty")

    session = SessionLocal()

    try:
        file = session.query(VaultFile).filter_by(id=file_id).first()

        if file is None:
            raise ValueError("File not found")

        file.original_name = new_name.strip()

        session.commit()

        return True

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def delete_file(file_id):
    session = SessionLocal()

    try:
        file = session.query(VaultFile).filter_by(id=file_id).first()

        if file is None:
            raise ValueError("File not found")

        session.delete(file)
        session.commit()

        return True

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def move_file(file_id, new_folder_path):
    new_folder_path = normalize_path(new_folder_path)

    session = SessionLocal()

    try:
        file = session.query(VaultFile).filter_by(id=file_id).first()

        if file is None:
            raise ValueError("File not found")

        file.folder_path = new_folder_path

        session.commit()

        return True

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()
