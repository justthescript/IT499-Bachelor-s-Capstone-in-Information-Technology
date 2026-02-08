from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ApplicationStatusBase(BaseModel):
    name: str = Field(max_length=100)
    order: int = Field(default=0)
    is_closed: bool = False
    color: str = Field(max_length=50, default="gray")


class ApplicationStatusCreate(ApplicationStatusBase):
    pass


class ApplicationStatusUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    order: Optional[int] = None
    is_closed: Optional[bool] = None
    color: Optional[str] = Field(None, max_length=50)


class ApplicationStatus(ApplicationStatusBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
