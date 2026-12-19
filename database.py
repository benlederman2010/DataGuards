"""הגדרת החיבור ל־SQLite, הפעלת מפתחות זרים ויצירת סשנים משותפים."""

from pathlib import Path
import os
from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DB_PATH = Path(os.environ.get("DATAGUARDS_DB", Path(__file__).resolve().parent / "vault.db")).resolve()
engine = create_engine(URL.create("sqlite", database=str(DB_PATH)), echo=False)


@event.listens_for(engine, "connect")
def enable_fk(dbapi_connection, connection_record):
    """מפעיל אכיפת מפתחות זרים בכל חיבור SQLite."""
    dbapi_connection.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    """מחלקת הבסיס המשותפת למודלי SQLAlchemy."""
    pass


SessionLocal = sessionmaker(bind=engine)
