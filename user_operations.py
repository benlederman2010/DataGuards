"""User creation and password verification for DataGuards."""
import hashlib
import hmac
import secrets

from sqlalchemy.exc import IntegrityError
from database import SessionLocal
from models import VaultUser
import bcrypt

ITERATIONS = 600_000


def hash_password(password):
    """יוצר גיבוב סיסמה עם מלח אקראי באמצעות bcrypt."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password cannot be empty")
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Password cannot exceed 72 bytes")
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password, encoded):
    """משווה סיסמה לגיבוב השמור באופן בטוח."""
    try:
        if not isinstance(password, str) or not isinstance(encoded, str):
            return False
        password_bytes = password.encode("utf-8")
        if len(password_bytes) > 72:
            return False
        return bcrypt.checkpw(password_bytes, encoded.encode("utf-8"))
    except (AttributeError, TypeError, ValueError):
        return False


def create_user(username, password):
    """יוצר משתמש עם סיסמה מגובבת ומחזיר את המזהה שלו."""
    if not isinstance(username, str) or not username.strip() or len(username.strip()) > 50:
        raise ValueError("Username must contain 1 to 50 characters")
    password_hash = hash_password(password)
    with SessionLocal() as session:
        try:
            user = VaultUser(username=username.strip(), password_hash=password_hash)
            session.add(user)
            session.flush()
            user_id = user.id
            session.commit()
            return user_id
        except IntegrityError as exc:
            session.rollback()
            raise ValueError("Username already exists") from exc


def authenticate(username, password):
    """מחזיר מזהה של משתמש פעיל כאשר הסיסמה תואמת."""
    if not isinstance(username, str) or not username.strip():
        return None
    with SessionLocal() as session:
        user = session.query(VaultUser).filter_by(username=username.strip(), is_active=True).first()
        if user and verify_password(password, user.password_hash):
            return user.id
        return None
