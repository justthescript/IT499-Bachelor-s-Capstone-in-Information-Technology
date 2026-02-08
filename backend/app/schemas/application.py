from datetime import datetime
from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, EmailStr
from app.schemas.application_status import ApplicationStatus
from app.schemas.user import User


def get_reference_name(custom_questions: Optional[List[Dict[str, Any]]], question_order: int) -> str:
    """
    Extract reference name from custom questions.
    Question 50 = Reference 1: Name
    Question 54 = Reference 2: Name
    """
    if not custom_questions:
        return "Reference"

    for q in custom_questions:
        if not isinstance(q, dict):
            continue

        if q.get("order") == question_order:
            answer = q.get("answer_json")
            if answer:
                name = str(answer).strip().strip('"').strip()
                if name and name.lower() not in ["none", "n/a", "na", ""]:
                    return name
            break

    return "Reference"


class ApplicationCounts(BaseModel):
    """Application counts by type."""
    total: int
    foster: int
    adoption: int


class BulkApplicationUpdate(BaseModel):
    """Bulk update multiple applications."""
    application_ids: List[int]
    action: Literal["update", "delete"] = "update"
    custom_status_id: Optional[int] = None
    assigned_user_id: Optional[int] = None


class CustomQuestion(BaseModel):
    """Custom question with order, question text, and answer."""
    order: Optional[int] = None
    question: Optional[str] = None
    answer_json: Optional[Any] = None


class ApplicationBase(BaseModel):
    pawlytics_id: str
    applicant_name: str
    applicant_email: EmailStr
    applicant_phone: Optional[str] = None
    application_type: str
    submitted_at: datetime
    applying_for: Optional[str] = None  # Pet name they're applying for
    second_choice: Optional[str] = None  # Second choice pet from Q3
    custom_questions: Optional[List[CustomQuestion]] = None  # Q&A from application
    pawlytics_payload: Dict[str, Any]


class ApplicationCreate(ApplicationBase):
    custom_status_id: Optional[int] = None
    assigned_user_id: Optional[int] = None
    internal_summary: Optional[str] = None
    internal_notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    custom_status_id: Optional[int] = None
    assigned_user_id: Optional[int] = None
    internal_summary: Optional[str] = None
    internal_notes: Optional[str] = None
    scorecard_vet_check: Optional[bool] = None
    scorecard_reference_1: Optional[bool] = None
    scorecard_reference_2: Optional[bool] = None
    scorecard_virtual_home_visit: Optional[bool] = None


class ApplicationList(BaseModel):
    id: int
    pawlytics_id: str
    applicant_name: str
    applicant_email: EmailStr
    application_type: str
    submitted_at: datetime
    applying_for: Optional[str] = None  # Pet name for filtering
    second_choice: Optional[str] = None  # Second choice pet from Q3
    custom_questions: Optional[List[CustomQuestion]] = None  # Q&A from application
    custom_status: Optional[ApplicationStatus] = None
    assigned_user: Optional[User] = None

    class Config:
        from_attributes = True


class Application(ApplicationBase):
    id: int
    custom_status_id: Optional[int] = None
    assigned_user_id: Optional[int] = None
    internal_summary: Optional[str] = None
    internal_notes: Optional[str] = None
    scorecard_vet_check: bool = False
    scorecard_reference_1: bool = False
    scorecard_reference_2: bool = False
    scorecard_virtual_home_visit: bool = False
    created_at: datetime
    updated_at: datetime
    custom_status: Optional[ApplicationStatus] = None
    assigned_user: Optional[User] = None

    class Config:
        from_attributes = True
