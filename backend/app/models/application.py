from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, Text, JSON
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Pawlytics fields
    pawlytics_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    applicant_name: Mapped[str] = mapped_column(String(255), nullable=False)
    applicant_email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    applicant_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    application_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    submitted_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False, index=True)
    applying_for: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)  # Pet name they're applying for
    second_choice: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)  # Second choice pet from Q3
    custom_questions: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)  # Array of Q&A objects
    pawlytics_payload: Mapped[dict] = mapped_column(JSON, nullable=False)

    # Internal fields
    custom_status_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("application_statuses.id"), nullable=True, index=True
    )
    assigned_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    internal_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    internal_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Scorecard fields
    scorecard_vet_check: Mapped[bool] = mapped_column(default=False, nullable=False)
    scorecard_reference_1: Mapped[bool] = mapped_column(default=False, nullable=False)
    scorecard_reference_2: Mapped[bool] = mapped_column(default=False, nullable=False)
    scorecard_virtual_home_visit: Mapped[bool] = mapped_column(default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    custom_status: Mapped[Optional["ApplicationStatus"]] = relationship(
        "ApplicationStatus", back_populates="applications"
    )
    assigned_user: Mapped[Optional["User"]] = relationship(
        "User", back_populates="assigned_applications", foreign_keys=[assigned_user_id]
    )
    tasks: Mapped[list["Task"]] = relationship("Task", back_populates="application", cascade="all, delete-orphan")
    foster: Mapped[Optional["Foster"]] = relationship("Foster", back_populates="application", uselist=False)
