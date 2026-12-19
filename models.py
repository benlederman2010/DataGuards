"""מודלי ORM למשתמשים, לקבצים ולהרשאות בכספת."""

from sqlalchemy import Column, Integer, String, LargeBinary, ForeignKey, Boolean, DateTime, UniqueConstraint
from datetime import datetime
from database import Base
from sqlalchemy.orm import relationship

class VaultFile(Base):
    """קובץ בכספת, כולל תוכן בינארי, בעלים ונתיב לוגי."""
    __tablename__ = "files"
    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    original_name = Column(String(255), nullable=False)
    folder_path = Column(String(500), nullable=False, default="/")
    content = Column(LargeBinary, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    owner = relationship("VaultUser", back_populates="files")
    permissions = relationship("FilePermission", back_populates="file", cascade="all, delete-orphan")

class VaultUser(Base):
    """משתמש בכספת ופרטי החשבון שלו."""
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    files = relationship("VaultFile", back_populates="owner")
    permissions = relationship("FilePermission", back_populates="user")

class FilePermission(Base):
    """הרשאות אישיות של משתמש לקובץ מסוים."""
    __tablename__ = "file_permissions"

    id = Column(Integer, primary_key=True)
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    can_view = Column(Boolean, nullable=False, default=False)
    can_download = Column(Boolean, nullable=False, default=False)
    can_edit = Column(Boolean, nullable=False, default=False)
    can_delete = Column(Boolean, nullable=False, default=False)
    granted_at = Column(DateTime, nullable=False, default=datetime.now)
    __table_args__ = (UniqueConstraint("file_id", "user_id"),)

    user = relationship("VaultUser", back_populates="permissions")
    file = relationship("VaultFile", back_populates="permissions")

# Names used in the worksheet and in earlier project code refer to the same model.
User = VaultUser
