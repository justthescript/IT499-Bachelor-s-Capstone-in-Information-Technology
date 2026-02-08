from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, Text, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base
import enum


class FosterStatus(str, enum.Enum):
    PENDING = "Pending"
    ACTIVE = "Active"
    VACATION = "Vacation"
    RETIRED = "Retired"


class FosterAvailability(str, enum.Enum):
    UNAVAILABLE = "Unavailable"
    EMPTY_FOSTER = "Empty Foster"
    AVAILABLE = "Available Foster"
    AT_CAPACITY = "At Capacity"


class Foster(Base):
    __tablename__ = "fosters"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    application_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("applications.id"), nullable=True, unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    foster_status: Mapped[FosterStatus] = mapped_column(
        SQLEnum(FosterStatus, native_enum=False, length=50), nullable=False, default=FosterStatus.ACTIVE
    )
    capacity_max: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    preferences: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    important_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_profile_update: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    availability: Mapped[FosterAvailability] = mapped_column(
        SQLEnum(FosterAvailability, native_enum=False, length=50),
        nullable=False,
        default=FosterAvailability.UNAVAILABLE,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    application: Mapped[Optional["Application"]] = relationship("Application", back_populates="foster")
    assignments: Mapped[list["Assignment"]] = relationship(
        "Assignment", back_populates="foster", cascade="all, delete-orphan"
    )
