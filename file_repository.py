
from datetime import datetime

from sqlalchemy import select, delete

from database import SessionLocal
from models import VaultFile, FilePermission


class FileRepository:

    # העלאת קובץ ושמירתו במסד הנתונים
    def upload_file(self, actor_user_id, filename, content, folder_path="/"):
        with SessionLocal() as session:
            try:
                new_file = VaultFile(
                    owner_id=actor_user_id,
                    original_name=filename,
                    content=content,
                    folder_path=folder_path,
                    size_bytes=len(content)
                )

                session.add(new_file)
                session.commit()

                return new_file.id

            except Exception:
                session.rollback()
                raise

    # חיפוש פרטי קובץ בלי לטעון את התוכן שלו
    def get_file_by_id(self, file_id):
        with SessionLocal() as session:
            stmt = select(
                VaultFile.id,
                VaultFile.owner_id,
                VaultFile.original_name,
                VaultFile.folder_path,
                VaultFile.size_bytes,
                VaultFile.uploaded_at
            ).where(
                VaultFile.id == file_id
            )

            file = session.execute(stmt).mappings().first()

            if file is None:
                return None

            return dict(file)

    # טעינת תוכן הקובץ לאחר בדיקת הרשאות ב-Service
    def get_file_content(self, file_id):
        with SessionLocal() as session:
            stmt = select(
                VaultFile.content
            ).where(
                VaultFile.id == file_id
            )

            return session.execute(stmt).scalar_one_or_none()

    # הצגת הקבצים של המשתמש
    def get_my_files(self, actor_user_id):
        with SessionLocal() as session:
            stmt = select(
                VaultFile.id.label("file_id"),
                VaultFile.original_name,
                VaultFile.folder_path,
                VaultFile.size_bytes,
                VaultFile.uploaded_at
            ).where(
                VaultFile.owner_id == actor_user_id
            )

            files = session.execute(stmt).mappings().all()

            return [dict(file) for file in files]

    # מחיקת קובץ וההרשאות הקשורות אליו
    def delete_file(self, file_id):
        with SessionLocal() as session:
            try:
                file = session.get(VaultFile, file_id)

                if file is None:
                    return False

                session.delete(file)
                session.commit()

                return True

            except Exception:
                session.rollback()
                raise


    # שינוי שם של קובץ
    def rename_file(self, file_id, new_name):
        with SessionLocal() as session:
            try:
                file = session.get(VaultFile, file_id)

                if file is None:
                    return False

                file.original_name = new_name
                file.updated_at = datetime.now()

                session.commit()

                return True

            except Exception:
                session.rollback()
                raise
