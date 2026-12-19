"""יצירת הטבלאות החסרות במסד הנתונים בלי למחוק נתונים קיימים."""

from database import Base, engine
import models  # Register all mapped tables before create_all.


def main():
    """יוצר טבלאות חסרות בלי למחוק נתונים קיימים."""
    Base.metadata.create_all(engine)


if __name__ == "__main__":
    main()

