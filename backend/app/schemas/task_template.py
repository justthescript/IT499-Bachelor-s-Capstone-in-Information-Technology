from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TaskTemplateBase(BaseModel):
    name: str = Field(max_length=255)
    trigger_status_id: int
    task_title: str = Field(max_length=255)
    task_description: Optional[str] = None
    days_until_due: Optional[int] = None


class TaskTemplateCreate(TaskTemplateBase):
    pass


class TaskTemplate(TaskTemplateBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
