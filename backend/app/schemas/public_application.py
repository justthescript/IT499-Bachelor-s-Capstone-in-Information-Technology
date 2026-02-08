from typing import List, Any, Optional
from pydantic import BaseModel, Field, EmailStr


class ApplicationAnswer(BaseModel):
    """Single answer to an application question."""
    question_id: int
    question_text: str
    answer: Any  # Can be string, number, list, etc.


class PublicApplicationSubmit(BaseModel):
    """Public application submission."""
    application_type: str = Field(..., pattern="^(foster|adoption)$")
    applicant_name: str = Field(..., min_length=1, max_length=200)
    applicant_email: EmailStr
    applicant_phone: Optional[str] = Field(None, max_length=20)
    answers: List[ApplicationAnswer]


class PublicApplicationResponse(BaseModel):
    """Response after submitting application."""
    success: bool
    message: str
    application_id: Optional[int] = None
