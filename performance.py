# performance.py - מדידות ביצועים

import hashlib
import os
import time
from pathlib import Path

from sqlalchemy import select
from database import SessionLocal, engine
from models import VaultUser, VaultFile

DB_FILE = Path("vault.db")
MIB = 1024 * 1024
TEST_FOLDER = "/perf_test_student4/"


def db_size():
    return DB_FILE.stat().st_size


def get_or_create_test_user(session):
    user = session.execute(
        select(VaultUser).where(VaultUser.username == "perf_user")
    ).scalar_one_or_none()

    if user is None:
        user = VaultUser(
            username="perf_user",
            password_hash="not-a-real-hash"
        )
        session.add(user)
        session.flush()

    return user


def test_save_and_load_1mib():
    """שמירה ושליפה של 1MiB, גודל DB והשוואת SHA256."""

    raw = os.urandom(1 * MIB)
    original_hash = hashlib.sha256(raw).hexdigest()
    size_before = db_size()

    with SessionLocal() as session:
        owner = get_or_create_test_user(session)

        t0 = time.perf_counter()
        item = VaultFile(
            owner_id=owner.id,
            original_name="perf_1mib.bin",
            folder_path=TEST_FOLDER,
            content=raw,
            size_bytes=len(raw)
        )
        session.add(item)
        session.commit()

        save_time = time.perf_counter() - t0
        file_id = item.id

    size_after = db_size()

    with SessionLocal() as session:
        t0 = time.perf_counter()
        restored = session.get(VaultFile, file_id).content
        load_time = time.perf_counter() - t0

    restored_hash = hashlib.sha256(restored).hexdigest()
    assert original_hash == restored_hash, "ה-hash שונה! הקובץ נפגע"

    print("=== שמירה ושליפה של 1 MiB ===")
    print(f"זמן שמירה:  {save_time * 1000:.2f} ms")
    print(f"זמן שליפה:  {load_time * 1000:.2f} ms")
    print(f"גודל vault.db לפני:  {size_before:,} בתים")
    print(f"גודל vault.db אחרי:  {size_after:,} בתים")
    print(f"תוספת: {size_after - size_before:,} בתים")
    print(f"תוכן הקובץ: {len(raw):,} בתים")
    print(f"SHA256 זהה: {original_hash == restored_hash}")

    return file_id


def test_list_with_and_without_blob(n_files=20, file_size=256 * 1024):
    """השוואת שליפת מטא-דאטה לשליפה הכוללת BLOB."""

    with SessionLocal() as session:
        owner = get_or_create_test_user(session)

        for i in range(n_files):
            data = os.urandom(file_size)
            session.add(
                VaultFile(
                    owner_id=owner.id,
                    original_name=f"perf_list_{i}.bin",
                    folder_path=TEST_FOLDER,
                    content=data,
                    size_bytes=len(data)
                )
            )

        session.commit()

    with SessionLocal() as session:
        t0 = time.perf_counter()
        light = session.execute(
            select(
                VaultFile.id,
                VaultFile.original_name,
                VaultFile.size_bytes
            ).where(VaultFile.folder_path == TEST_FOLDER)
        ).all()
        t_light = time.perf_counter() - t0

        t0 = time.perf_counter()
        heavy = session.execute(
            select(
                VaultFile.id,
                VaultFile.original_name,
                VaultFile.size_bytes,
                VaultFile.content
            ).where(VaultFile.folder_path == TEST_FOLDER)
        ).all()
        t_heavy = time.perf_counter() - t0

    print(f"\n=== רשימה של {len(light)} קבצים ===")
    print(f"בלי content: {t_light * 1000:.2f} ms")
    print(
        f"עם content: {t_heavy * 1000:.2f} ms "
        f"(נטענו כ-{sum(len(r.content) for r in heavy) / MIB:.1f} MiB לזיכרון)"
    )


def cleanup():
    """מחיקת נתוני הבדיקה בלבד."""

    with SessionLocal() as session:
        session.query(VaultFile).filter(
            VaultFile.folder_path == TEST_FOLDER,
            VaultFile.owner_id == session.query(VaultUser.id).filter(
                VaultUser.username == "perf_user"
            ).scalar_subquery()
        ).delete(synchronize_session=False)

        session.query(VaultUser).filter(
            VaultUser.username == "perf_user"
        ).delete(synchronize_session=False)

        session.commit()

    size_before_vacuum = db_size()

    with engine.connect() as conn:
        conn.exec_driver_sql("VACUUM")

    print(
        f"\nאחרי מחיקה: {size_before_vacuum:,} בתים. "
        f"אחרי VACUUM: {db_size():,} בתים"
    )


if __name__ == "__main__":
    try:
        test_save_and_load_1mib()
        test_list_with_and_without_blob()
    finally:
        cleanup()

    print("""
=== סעיף ד: האם גודל ה-DB שווה לגודל התוכן? ===
לא בהכרח. SQLite שומר נתונים בדפים (pages) בגודל קבוע,
ותוכן גדול מפוצל על פני דפי overflow. יש גם מטא-דאטה
ואינדקסים. לאחר מחיקה, הקובץ לא בהכרח מתכווץ מעצמו;
הדפים נשארים פנויים עד ביצוע VACUUM.
""")
