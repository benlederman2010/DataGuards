"""בדיקת שש שאילתות הקריאה באמצעות מסד SQLite בזיכרון."""


# test_queries.py - בדיקות לשאילתות על בסיס נתונים זמני בזיכרון

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from database import Base
from models import VaultUser, VaultFile, FilePermission
import queries


def test_all_queries():
    """בודק את שש השאילתות מול נתונים ידועים."""
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _fk(conn, rec):
        """מפעיל מפתחות זרים במסד הבדיקה."""
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    with Session() as s:
        alice = VaultUser(username="alice", password_hash="h1")
        bob = VaultUser(username="bob", password_hash="h2")
        carol = VaultUser(username="carol", password_hash="h3", is_active=False)
        dan = VaultUser(username="dan", password_hash="h4")

        s.add_all([alice, bob, carol, dan])
        s.flush()

        def mk(owner, name, folder, data):
            """יוצר רשומת קובץ לצורך בדיקת השאילתות."""
            f = VaultFile(
                owner_id=owner.id,
                original_name=name,
                folder_path=folder,
                content=data,
                size_bytes=len(data)
            )
            s.add(f)
            s.flush()
            return f

        f1 = mk(alice, "a.txt", "/לימודים/", b"aaa")
        f2 = mk(alice, "b.txt", "/לימודים/", b"bbbb")
        f3 = mk(bob, "c.pdf", "/", b"cc")

        s.add_all([
            FilePermission(file_id=f1.id, user_id=bob.id,
                           can_view=True, can_download=True),
            FilePermission(file_id=f2.id, user_id=bob.id,
                           can_view=True, can_download=False),
            FilePermission(file_id=f3.id, user_id=alice.id,
                           can_view=False, can_download=True),
        ])
        s.commit()

        ids = {
            "alice": alice.id,
            "bob": bob.id,
            "dan": dan.id,
            "f1": f1.id,
            "f2": f2.id,
            "f3": f3.id
        }

    with Session() as s:
        # 1. משתמשים פעילים
        assert [r.username for r in queries.get_active_users(s)] == [
            "alice", "bob", "dan"
        ]

        # 2. קבצים לפי בעלים
        assert [
            (r.original_name, r.size_bytes)
            for r in queries.get_files_by_owner(s, ids["alice"])
        ] == [("a.txt", 3), ("b.txt", 4)]

        # 3. קבצים בתיקייה
        assert len(queries.get_files_in_folder(s, "/לימודים/")) == 2
        assert queries.get_files_in_folder(s, "/לא-קיים/") == []

        # 4. משתמשים עם הרשאת הורדה
        assert [
            r.username
            for r in queries.get_users_with_download_permission(s, ids["f1"])
        ] == ["bob"]

        assert queries.get_users_with_download_permission(s, ids["f2"]) == []

        # 5. קבצים שהמשתמש רשאי לצפות בהם
        assert [
            r.original_name
            for r in queries.get_viewable_files(s, ids["bob"])
        ] == ["a.txt", "b.txt", "c.pdf"]

        assert [
            r.original_name
            for r in queries.get_viewable_files(s, ids["alice"])
        ] == ["a.txt", "b.txt"]

        # 6. ספירת קבצים לכל בעלים
        counts = {
            r.username: r.file_count
            for r in queries.count_files_per_owner(s)
        }

        assert counts == {
            "alice": 2,
            "bob": 1,
            "carol": 0,
            "dan": 0
        }, counts

    engine.dispose()
