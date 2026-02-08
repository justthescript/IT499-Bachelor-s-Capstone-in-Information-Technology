from datetime import datetime, timezone
from typing import Optional
import enum
from sqlalchemy import String, Integer, Text, Boolean, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import TIMESTAMP, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base


class QuestionType(str, enum.Enum):
    """Type of question answer input."""
    DROPDOWN = "dropdown"
    NUMBER = "number"
    TEXT = "text"
    RADIO = "radio"
    CHECKBOX = "checkbox"


class ApplicationType(str, enum.Enum):
    """Type of application the question belongs to."""
    FOSTER = "foster"
    ADOPTION = "adoption"
    FOSTER_PROFILE = "foster_profile"  # For the foster profile completion form


class ApplicationQuestion(Base):
    """Custom questions for application forms (Foster, Adoption, Foster Profile)."""
    __tablename__ = "application_questions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    application_type: Mapped[ApplicationType] = mapped_column(
        SQLEnum(ApplicationType), nullable=False, index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[QuestionType] = mapped_column(SQLEnum(QuestionType), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # For dropdown, radio, and checkbox options (JSON array of strings)
    options: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Optional helper text
    helper_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # For number type - min/max validation
    min_value: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_value: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
