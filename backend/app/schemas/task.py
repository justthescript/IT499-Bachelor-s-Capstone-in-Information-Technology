from datetime import datetime, date
from typing import Optional, List, Literal
from pydantic import BaseModel, Field
from app.models.task import TaskStatus, TaskPriority


class TaskBase(BaseModel):
    title: str = Field(max_length=255)
    description: Optional[str] = None
    owner_user_id: Optional[int] = None
    due_date: Optional[date] = None
    status: TaskStatus = TaskStatus.NOT_STARTED
    priority: TaskPriority = TaskPriority.MEDIUM


class TaskCreate(TaskBase):
    application_id: Optional[int] = None
    pet_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    owner_user_id: Optional[int] = None
    due_date: Optional[date] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    is_archived: Optional[bool] = None


class Task(TaskBase):
    id: int
    application_id: Optional[int] = None
    pet_id: Optional[int] = None
    is_archived: bool = False
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BulkTaskUpdate(BaseModel):
    """Bulk update multiple tasks."""
    task_ids: List[int]
    action: Literal["update", "delete", "archive"] = "update"
    status: Optional[TaskStatus] = None
    owner_user_id: Optional[int] = None
    priority: Optional[TaskPriority] = None
