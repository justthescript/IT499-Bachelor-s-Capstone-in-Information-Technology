from datetime import datetime, date
from typing import Optional, List, Literal
from pydantic import BaseModel, Field


class PetEventBase(BaseModel):
    title: str = Field(max_length=255)
    description: Optional[str] = None
    event_type: Literal["medical", "appointment", "reminder", "other"] = "other"
    event_date: datetime
    reminder_date: Optional[datetime] = None


class PetEventCreate(PetEventBase):
    pet_id: int


class PetEventUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    event_type: Optional[Literal["medical", "appointment", "reminder", "other"]] = None
    event_date: Optional[datetime] = None
    reminder_date: Optional[datetime] = None
    is_completed: Optional[bool] = None


class PetEvent(PetEventBase):
    id: int
    pet_id: int
    is_completed: bool = False
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PetBase(BaseModel):
    name: str = Field(max_length=255)
    species: str = Field(default="Dog", max_length=50)
    breed: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None
    special_needs: Optional[str] = None
    gender: Optional[str] = None
    weight_lbs: Optional[float] = None
    altered: Optional[bool] = None
    mixed: Optional[bool] = None
    estimated_birth_date: Optional[date] = None
    good_with_cats: Optional[bool] = None
    good_with_dogs: Optional[bool] = None
    good_with_children: Optional[bool] = None
    housetrained: Optional[bool] = None
    needs_experienced_adopter: Optional[bool] = None
    status: str = Field(default="Available", max_length=50)
    adoption_fee_amount: Optional[float] = None
    adoption_fee_currency: Optional[str] = "USD"
    location: Optional[str] = None
    images: List[str] = []


class PetCreate(PetBase):
    pawlytics_id: Optional[str] = None
    internal_id: Optional[str] = None
    pawlytics_payload: dict = {}


class PetUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    species: Optional[str] = None
    breed: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None
    special_needs: Optional[str] = None
    gender: Optional[str] = None
    weight_lbs: Optional[float] = None
    altered: Optional[bool] = None
    mixed: Optional[bool] = None
    estimated_birth_date: Optional[date] = None
    good_with_cats: Optional[bool] = None
    good_with_dogs: Optional[bool] = None
    good_with_children: Optional[bool] = None
    housetrained: Optional[bool] = None
    needs_experienced_adopter: Optional[bool] = None
    status: Optional[str] = None
    adoption_fee_amount: Optional[float] = None
    adoption_fee_currency: Optional[str] = None
    location: Optional[str] = None
    images: Optional[List[str]] = None
    internal_id: Optional[str] = None


class Pet(PetBase):
    id: int
    pawlytics_id: str
    internal_id: Optional[str] = None
    pawlytics_payload: dict = {}
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PetWithEvents(Pet):
    events: List[PetEvent] = []


class BulkPetUpdate(BaseModel):
    """Bulk update multiple pets."""
    pet_ids: List[int]
    action: Literal["update", "delete"] = "update"
    status: Optional[str] = None
    location: Optional[str] = None
