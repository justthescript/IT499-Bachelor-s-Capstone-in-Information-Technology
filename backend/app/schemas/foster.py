from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field
from app.models.foster import FosterStatus, FosterAvailability


class FosterBase(BaseModel):
    name: str = Field(max_length=255)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=50)
    foster_status: FosterStatus = FosterStatus.ACTIVE
    capacity_max: int = Field(default=1, ge=0)
    preferences: Optional[Dict[str, Any]] = None
    important_notes: Optional[str] = None


class FosterCreate(FosterBase):
    application_id: Optional[int] = None


class FosterUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    foster_status: Optional[FosterStatus] = None
    capacity_max: Optional[int] = Field(None, ge=0)
    preferences: Optional[Dict[str, Any]] = None
    important_notes: Optional[str] = None


class FosterProfileFormSubmit(BaseModel):
    capacity_max: int = Field(ge=0)
    preferences: Optional[Dict[str, Any]] = None
    important_notes: Optional[str] = None


class Foster(FosterBase):
    id: int
    application_id: Optional[int] = None
    availability: FosterAvailability
    last_profile_update: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
