from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, Enum as SQLEnum, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base
import enum


class UserRole(str, enum.Enum):
    ADMIN = "Admin"
    COORDINATOR = "Coordinator"
    VOLUNTEER = "Volunteer"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, native_enum=False, length=50), nullable=False, default=UserRole.VOLUNTEER
    )
    role_id: Mapped[Optional[int]] = mapped_column(ForeignKey("roles.id"), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    assigned_applications: Mapped[list["Application"]] = relationship(
        "Application", back_populates="assigned_user", foreign_keys="Application.assigned_user_id"
    )
    owned_tasks: Mapped[list["Task"]] = relationship("Task", foreign_keys="Task.owner_user_id", back_populates="owner_user")
    created_tasks: Mapped[list["Task"]] = relationship("Task", foreign_keys="Task.created_by_user_id", back_populates="created_by_user")
    audit_logs: Mapped[list["AuditLog"]] = relationship("AuditLog", back_populates="user")
    role_obj: Mapped[Optional["Role"]] = relationship("Role", back_populates="users")
