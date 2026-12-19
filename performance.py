"""Measure against the configured SQLite database, cleaning up only our own rows."""
import hashlib
import os
from time import perf_counter
from uuid import uuid4

from sqlalchemy import select
from database import DB_PATH, SessionLocal
from models import VaultFile


def measure(owner_id):
    """מודד ביצועים ומסיר בסיום את הרשומות שיצר למדידה."""
    folder = f"/benchmark_{uuid4().hex}/"
    created_ids = []
    raw = os.urandom(1024 * 1024)
    before = DB_PATH.stat().st_size
    try:
        start = perf_counter()
        with SessionLocal.begin() as session:
            item = VaultFile(owner_id=owner_id, original_name="perf_1mib.bin",
                             folder_path=folder, content=raw, size_bytes=len(raw))
            session.add(item)
            session.flush()
            first_id = item.id
        created_ids.append(first_id)
        save_ms = (perf_counter() - start) * 1000
        after = DB_PATH.stat().st_size
        start = perf_counter()
        with SessionLocal() as session:
            restored = session.get(VaultFile, first_id).content
        read_ms = (perf_counter() - start) * 1000
        assert hashlib.sha256(raw).digest() == hashlib.sha256(restored).digest()

        extra_ids = []
        with SessionLocal.begin() as session:
            for i in range(20):
                data = os.urandom(256 * 1024)
                item = VaultFile(owner_id=owner_id, original_name=f"perf_list_{i}.bin",
                                 folder_path=folder, content=data, size_bytes=len(data))
                session.add(item)
                session.flush()
                extra_ids.append(item.id)
        created_ids.extend(extra_ids)
        with SessionLocal() as session:
            start = perf_counter()
            light = session.execute(select(VaultFile.id, VaultFile.original_name, VaultFile.size_bytes)
                .where(VaultFile.folder_path == folder)).all()
            metadata_ms = (perf_counter() - start) * 1000
            start = perf_counter()
            heavy = session.execute(select(VaultFile.id, VaultFile.original_name,
                VaultFile.size_bytes, VaultFile.content)
                .where(VaultFile.folder_path == folder)).all()
            blob_ms = (perf_counter() - start) * 1000
        assert len(light) == len(heavy) == 21
        return {"database": DB_PATH.name, "save_ms": round(save_ms, 2),
                "read_ms": round(read_ms, 2), "db_before": before, "db_after": after,
                "content_bytes": len(raw), "sha256_equal": True, "list_files": len(light),
                "metadata_ms": round(metadata_ms, 2), "with_blob_ms": round(blob_ms, 2),
                "blob_bytes_loaded": sum(len(row.content) for row in heavy)}
    finally:
        if created_ids:
            with SessionLocal.begin() as session:
                for file_id in created_ids:
                    item = session.get(VaultFile, file_id)
                    if item is not None and item.owner_id == owner_id and item.folder_path == folder:
                        session.delete(item)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("owner_id", type=int)
    args = parser.parse_args()
    print(measure(args.owner_id))
    print("SQLite may retain free pages after deletion. File growth can differ from BLOB size.")

