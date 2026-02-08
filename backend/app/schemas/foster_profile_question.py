from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class QuestionBase(BaseModel):
    question_text: str = Field(..., min_length=1, max_length=1000)
    question_type: str = Field(..., pattern="^(dropdown|number|text|radio|checkbox)$")
    is_required: bool = True
    order: int = 0
    is_active: bool = True
    options: Optional[list[str]] = None
    helper_text: Optional[str] = None
    min_value: Optional[int] = None
    max_value: Optional[int] = None


class QuestionCreate(QuestionBase):
    pass


class QuestionUpdate(BaseModel):
    question_text: Optional[str] = Field(None, min_length=1, max_length=1000)
    question_type: Optional[str] = Field(None, pattern="^(dropdown|number|text|radio|checkbox)$")
    is_required: Optional[bool] = None
    order: Optional[int] = None
    is_active: Optional[bool] = None
    options: Optional[list[str]] = None
    helper_text: Optional[str] = None
    min_value: Optional[int] = None
    max_value: Optional[int] = None


class Question(QuestionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
