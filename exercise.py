"""Exercise the vault operations against the configured SQLite database."""
from uuid import uuid4
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from database import DB_PATH, SessionLocal
from models import VaultFile, VaultUser
from sqlalchemy import select, func
from init_db import main as init_db
import user_operations as users
import permission_operations as permissions
import file_operations as files
import queries
from performance import measure


def main():
    """מריץ תרחיש פעולות מול המסד ומנקה את הרשומות שיצר."""
    init_db()
    print("Database:", DB_PATH.name)
    with SessionLocal() as session:
        rows = session.execute(select(VaultFile.id, VaultFile.size_bytes, func.length(VaultFile.content))).all()
        assert all(size == actual for _, size, actual in rows)
        print("Stored file IDs:", [row.id for row in rows])
        print("Stored user IDs:", list(session.scalars(select(VaultUser.id))))
    token = uuid4().hex[:12]
    created_users = []
    created_files = []
    try:
        owner = users.create_user(f"exercise_{token}_owner", "exercise-only-password")
        created_users.append(owner)
        guest = users.create_user(f"exercise_{token}_guest", "exercise-only-password")
        created_users.append(guest)
        fid = files.upload_file(owner, "sample.txt", b"Content 0", "/school/")
        created_files.append((fid, owner))
        print("Test user IDs:", created_users, "Test file ID:", fid)
        try:
            files.download_file(fid, guest)
            raise AssertionError("Unauthorized download succeeded")
        except PermissionError:
            print("Unauthorized download blocked")
        permissions.grant_permission(owner, fid, guest, can_view=True, can_download=True)
        downloaded = files.download_file(fid, guest)
        with TemporaryDirectory() as folder:
            target = Path(folder) / "restored.txt"
            with target.open("wb") as output:
                output.write(downloaded)
            assert sha256(target.read_bytes()).digest() == sha256(b"Content 0").digest()
        print("Client restore SHA256 verified")
        print("Users:", queries.active_users())
        print("Owner files:", queries.owner_files(owner))
        print("Folder:", queries.files_in_folder("/school/"))
        print("Download users:", queries.download_users(fid, owner))
        print("Viewable:", queries.viewable_files(guest))
        print("Counts:", queries.file_counts())
        files.rename_file(fid, "renamed.txt", owner)
        files.move_file(fid, "/archive/", owner)
        print("Benchmark:", measure(owner))
        files.delete_file(fid, owner)
        created_files.remove((fid, owner))
        print("CRUD completed")
    finally:
        for fid, owner in created_files:
            with SessionLocal() as session:
                exists = session.get(VaultFile, fid) is not None
            if exists:
                files.delete_file(fid, owner)
        with SessionLocal.begin() as session:
            for user_id in created_users:
                user = session.get(VaultUser, user_id)
                if user is not None:
                    session.delete(user)
        print("Temporary exercise records removed")


if __name__ == "__main__":
    main()



