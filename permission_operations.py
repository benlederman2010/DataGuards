"""Authorization rules. Actor IDs must come from an authenticated server session."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from database import SessionLocal
from models import VaultUser, VaultFile, FilePermission

ACTIONS = {"view", "download", "edit", "delete"}


def require_active_user(session, user_id):
    """מוודא שהמשתמש קיים ופעיל."""
    if not session.query(VaultUser.id).filter_by(id=user_id, is_active=True).first():
        raise PermissionError("User is missing or inactive")


def has_permission(session, actor_user_id, file_id, action):
    """בודק בעלות או הרשאה מפורשת לפעולה המבוקשת."""
    if action not in ACTIONS:
        raise ValueError("Unknown permission")
    require_active_user(session, actor_user_id)
    owner = session.query(VaultFile.owner_id).filter_by(id=file_id).first()
    if owner is None:
        raise ValueError("File not found")
    if owner[0] == actor_user_id:
        return True
    column = getattr(FilePermission, "can_" + action)
    return session.query(FilePermission.id).filter(
        FilePermission.file_id == file_id,
        FilePermission.user_id == actor_user_id,
        column.is_(True)
    ).first() is not None


def require_permission(session, actor_user_id, file_id, action):
    """עוצר את הפעולה אם למשתמש אין הרשאה מתאימה."""
    if not has_permission(session, actor_user_id, file_id, action):
        raise PermissionError(f"Permission denied: {action}")


def grant_permission(actor_user_id, file_id, target_user_id, *,
                     can_view=False, can_download=False, can_edit=False, can_delete=False):
    """מעניק הרשאה רק כאשר המשתמש המבקש הוא בעל הקובץ."""
    with SessionLocal() as session:
        try:
            require_active_user(session, actor_user_id)
            owner = session.query(VaultFile.owner_id).filter_by(id=file_id).first()
            if owner is None:
                raise ValueError("File not found")
            if owner[0] != actor_user_id:
                raise PermissionError("Only the owner can grant permissions")
            require_active_user(session, target_user_id)
            permission = FilePermission(file_id=file_id, user_id=target_user_id,
                can_view=can_view, can_download=can_download,
                can_edit=can_edit, can_delete=can_delete)
            session.add(permission)
            session.flush()
            permission_id = permission.id
            session.commit()
            return permission_id
        except IntegrityError as exc:
            session.rollback()
            raise ValueError("Permission already exists or reference is invalid") from exc
        except Exception:
            session.rollback()
            raise
