from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import String, Integer, Date, Text, Boolean, Float, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import ARRAY, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base


class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    pawlytics_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    internal_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    species: Mapped[str] = mapped_column(String(50), nullable=False, default="Dog")
    breed: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    color: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    special_needs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    weight_lbs: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    altered: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    mixed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    estimated_birth_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    good_with_cats: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    good_with_dogs: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    good_with_children: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    housetrained: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    needs_experienced_adopter: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="Available", index=True)
    adoption_fee_amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    adoption_fee_currency: Mapped[Optional[str]] = mapped_column(String(10), nullable=True, default="USD")
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    images: Mapped[list] = mapped_column(ARRAY(String), default=list, nullable=False)
    pawlytics_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    events: Mapped[list["PetEvent"]] = relationship("PetEvent", back_populates="pet", cascade="all, delete-orphan")
    tasks: Mapped[list["Task"]] = relationship("Task", back_populates="pet")


class PetEvent(Base):
    __tablename__ = "pet_events"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, default="other")  # medical, appointment, reminder, other
    event_date: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    reminder_date: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    pet: Mapped["Pet"] = relationship("Pet", back_populates="events")
