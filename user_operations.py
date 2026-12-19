"""User creation and password verification for DataGuards."""
import hashlib
import hmac
import secrets

from sqlalchemy.exc import IntegrityError
from database import SessionLocal
from models import VaultUser

ITERATIONS = 600_000


def hash_password(password):
    """יוצר גיבוב סיסמה עם מלח אקראי באמצעות PBKDF2."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password cannot be empty")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, encoded):
    """משווה סיסמה לגיבוב השמור באופן בטוח."""
    try:
        algorithm, rounds, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or int(rounds) != ITERATIONS:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                     bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(digest.hex(), expected)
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
    with SessionLocal() as session:
        user = session.query(VaultUser).filter_by(username=username, is_active=True).first()
        if user and verify_password(password, user.password_hash):
            return user.id
        return None
