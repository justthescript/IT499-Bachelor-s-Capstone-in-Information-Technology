from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field
from app.models.assignment import AssignmentStatus


class AssignmentBase(BaseModel):
    foster_id: int
    pet_id: str = Field(max_length=255)
    start_date: date
    end_date: Optional[date] = None
    status: AssignmentStatus = AssignmentStatus.ACTIVE
    notes: Optional[str] = None


class AssignmentCreate(AssignmentBase):
    pass


class AssignmentUpdate(BaseModel):
    end_date: Optional[date] = None
    status: Optional[AssignmentStatus] = None
    notes: Optional[str] = None


class Assignment(AssignmentBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
