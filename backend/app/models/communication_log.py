from datetime import datetime
from typing import Optional
from sqlalchemy import String, DateTime, Text, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
import enum


class CommunicationChannel(str, enum.Enum):
    EMAIL = "email"
    SMS = "sms"


class CommunicationStatus(str, enum.Enum):
    SENT = "sent"
    FAILED = "failed"
    PENDING = "pending"


class CommunicationLog(Base):
    __tablename__ = "communication_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    recipient: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    channel: Mapped[CommunicationChannel] = mapped_column(
        SQLEnum(CommunicationChannel, native_enum=False, length=50), nullable=False
    )
    template_key: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    subject: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    body_preview: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    status: Mapped[CommunicationStatus] = mapped_column(
        SQLEnum(CommunicationStatus, native_enum=False, length=50), nullable=False, default=CommunicationStatus.SENT
    )
