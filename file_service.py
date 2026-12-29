
from file_repository import FileRepository


MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MiB


class FileService:

    def __init__(self):
        self.__repository = FileRepository()

    # העלאת קובץ
    def upload_file(self, actor_user_id, filename, content,
                    folder_path="/", declared_size=None):

        # בדיקה שהמשתמש מחובר
        if actor_user_id is None:
            raise PermissionError("NOT_AUTHENTICATED")

        # בדיקת שם הקובץ
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("INVALID_FILENAME")

        filename = filename.strip()

        if "/" in filename or "\\" in filename:
            raise ValueError("INVALID_FILENAME")

        # בדיקה שהתוכן הוא bytes
        if not isinstance(content, bytes):
            raise ValueError("INVALID_FILE_CONTENT")

        # בדיקה שהקובץ לא ריק
        if len(content) == 0:
            raise ValueError("EMPTY_FILE")

        # בדיקת גודל הקובץ
        if len(content) > MAX_FILE_SIZE:
            raise ValueError("FILE_TOO_LARGE")

        # בדיקה שהגודל שהוצהר מתאים לגודל בפועל
        if declared_size is not None and declared_size != len(content):
            raise ValueError("INVALID_FILE_SIZE")

        # שמירת הקובץ במסד הנתונים
        file_id = self.__repository.upload_file(
            actor_user_id,
            filename,
            content,
            folder_path
        )

        return file_id

    # הצגת הקבצים של המשתמש
    def get_my_files(self, actor_user_id):

        # בדיקה שהמשתמש מחובר
        if actor_user_id is None:
            raise PermissionError("NOT_AUTHENTICATED")

        # קבלת רשימת הקבצים מהמסד
        files = self.__repository.get_my_files(actor_user_id)

        return files

    # הורדת קובץ
    def download_file(self, actor_user_id, file_id):

        # בדיקה שהמשתמש מחובר
        if actor_user_id is None:
            raise PermissionError("NOT_AUTHENTICATED")

        # בדיקה שהקובץ קיים
        file = self.__repository.get_file_by_id(file_id)

        if file is None:
            raise FileNotFoundError("FILE_NOT_FOUND")

        # בדיקת בעלות זמנית
        if file["owner_id"] != actor_user_id:
            raise PermissionError("PERMISSION_DENIED")

        # טעינת תוכן הקובץ רק לאחר בדיקת ההרשאה
        content = self.__repository.get_file_content(file_id)

        return content

    # שינוי שם של קובץ
    def rename_file(self, actor_user_id, file_id, new_name):

        # בדיקה שהמשתמש מחובר
        if actor_user_id is None:
            raise PermissionError("NOT_AUTHENTICATED")

        # בדיקת השם החדש
        if not isinstance(new_name, str) or not new_name.strip():
            raise ValueError("INVALID_FILENAME")

        new_name = new_name.strip()

        if "/" in new_name or "\\" in new_name:
            raise ValueError("INVALID_FILENAME")

        # בדיקה שהקובץ קיים
        file = self.__repository.get_file_by_id(file_id)

        if file is None:
            raise FileNotFoundError("FILE_NOT_FOUND")

        # בדיקת בעלות
        if file["owner_id"] != actor_user_id:
            raise PermissionError("PERMISSION_DENIED")

        # שינוי השם ב-Repository
        return self.__repository.rename_file(file_id, new_name)

    # מחיקת קובץ
    def delete_file(self, actor_user_id, file_id):

        # בדיקה שהמשתמש מחובר
        if actor_user_id is None:
            raise PermissionError("NOT_AUTHENTICATED")

        # בדיקה שהקובץ קיים
        file = self.__repository.get_file_by_id(file_id)

        if file is None:
            raise FileNotFoundError("FILE_NOT_FOUND")

        # בדיקת בעלות
        if file["owner_id"] != actor_user_id:
            raise PermissionError("PERMISSION_DENIED")

        # מחיקת הקובץ ב-Repository
        return self.__repository.delete_file(file_id)
