"""שש שאילתות קריאה המחזירות מטא־דאטה בלי לטעון את תוכן הקבצים."""

# queries.py - שש שאילתות READ
# עיקרון: בוחרים רק עמודות מטא-דאטה. אף שאילתה לא מביאה את VaultFile.content.
from sqlalchemy import select, func, or_
from database import SessionLocal
from models import VaultUser, VaultFile, FilePermission
from permission_operations import require_active_user, require_permission
from folder_utils import normalize_path


def get_active_users(session):
    """(1) כל המשתמשים הפעילים."""
    stmt = (select(VaultUser.id, VaultUser.username, VaultUser.created_at)
            .where(VaultUser.is_active.is_(True))
            .order_by(VaultUser.username))
    return session.execute(stmt).all()


def get_files_by_owner(session, owner_id):
    """(2) שמות קבצים וגודלם של בעלים מסוים."""
    stmt = (select(VaultFile.id, VaultFile.original_name, VaultFile.size_bytes)
            .where(VaultFile.owner_id == owner_id)
            .order_by(VaultFile.original_name))
    return session.execute(stmt).all()


def get_files_in_folder(session, folder_path):
    """(3) קבצים בתיקייה לוגית (התאמה מדויקת של folder_path)."""
    stmt = (select(VaultFile.id, VaultFile.original_name,
                   VaultFile.folder_path, VaultFile.size_bytes)
            .where(VaultFile.folder_path == normalize_path(folder_path))
            .order_by(VaultFile.original_name))
    return session.execute(stmt).all()


def get_users_with_download_permission(session, file_id):
    """(4) משתמשים שיש להם הרשאת הורדה לקובץ (JOIN בין users ל-file_permissions)."""
    stmt = (select(VaultUser.id, VaultUser.username)
            .join(FilePermission, FilePermission.user_id == VaultUser.id)
            .where(FilePermission.file_id == file_id,
                   FilePermission.can_download.is_(True),
                   VaultUser.is_active.is_(True))
            .order_by(VaultUser.username))
    return session.execute(stmt).all()


def get_viewable_files(session, user_id):
    """(5) קבצים שהמשתמש רשאי לצפות בהם: שלו, או שניתנה לו הרשאת צפייה."""
    require_active_user(session, user_id)
    shared_ids = (select(FilePermission.file_id)
                  .where(FilePermission.user_id == user_id,
                         FilePermission.can_view.is_(True)))
    stmt = (select(VaultFile.id, VaultFile.original_name,
                   VaultFile.folder_path, VaultFile.size_bytes,
                   VaultFile.owner_id)
            .where(or_(VaultFile.owner_id == user_id,
                       VaultFile.id.in_(shared_ids)))
            .order_by(VaultFile.original_name))
    return session.execute(stmt).all()


def count_files_per_owner(session):
    """(6) ספירת קבצים לכל בעלים (LEFT JOIN כדי שגם משתמש עם 0 קבצים יופיע)."""
    stmt = (select(VaultUser.id, VaultUser.username, func.count(VaultFile.id).label("file_count"))
            .outerjoin(VaultFile, VaultFile.owner_id == VaultUser.id)
            .group_by(VaultUser.id, VaultUser.username)
            .order_by(VaultUser.username))
    return session.execute(stmt).all()


def _print_rows(title, rows):
    """מדפיס כותרת ותוצאות שאילתה."""
    print(f"\n--- {title} ---")
    if not rows:
        print("(אין תוצאות)")
    for row in rows:
        print(tuple(row))


if __name__ == "__main__":
    # הדגמה על vault.db הקיים. ה-IDs ו-folder_path כאן הם דוגמאות, התאימי לנתונים שלכם.
    with SessionLocal() as session:
        _print_rows("1. משתמשים פעילים", get_active_users(session))
        _print_rows("2. קבצים של משתמש 1", get_files_by_owner(session, 1))
        _print_rows("3. קבצים בתיקייה /לימודים/", get_files_in_folder(session, "/לימודים/"))
        _print_rows("4. מורשי הורדה לקובץ 1", get_users_with_download_permission(session, 1))
        _print_rows("5. קבצים שמשתמש 2 רשאי לצפות", get_viewable_files(session, 2))
        _print_rows("6. ספירת קבצים לכל בעלים", count_files_per_owner(session))



# Convenience entry points used by the integrated vault demonstration.
def active_users():
    """פותח סשן ומחזיר את המשתמשים הפעילים."""
    with SessionLocal() as session:
        return get_active_users(session)


def owner_files(owner_id):
    """מחזיר מטא־דאטה של קבצים לפי בעלים."""
    with SessionLocal() as session:
        return get_files_by_owner(session, owner_id)


def files_in_folder(folder_path):
    """מחזיר מטא־דאטה של קבצים בנתיב הלוגי המבוקש."""
    with SessionLocal() as session:
        return get_files_in_folder(session, folder_path)


def download_users(file_id, actor_user_id):
    """מחזיר לבעלים את המשתמשים בעלי הרשאת הורדה לקובץ."""
    with SessionLocal() as session:
        require_permission(session, actor_user_id, file_id, "view")
        owner = session.execute(select(VaultFile.owner_id).where(VaultFile.id == file_id)).scalar_one()
        if owner != actor_user_id:
            raise PermissionError("Owner required")
        return get_users_with_download_permission(session, file_id)


def viewable_files(user_id):
    """מחזיר קבצים שהמשתמש רשאי לצפות בהם."""
    with SessionLocal() as session:
        return get_viewable_files(session, user_id)


def file_counts():
    """מחזיר את מספר הקבצים לכל בעלים, כולל בעלים ללא קבצים."""
    with SessionLocal() as session:
        return count_files_per_owner(session)

