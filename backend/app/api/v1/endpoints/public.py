from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from app.db.session import get_db
from app.models.foster import Foster, FosterStatus
from app.models.application import Application
from app.schemas.foster import FosterProfileFormSubmit, Foster as FosterSchema
from app.schemas.public_application import (
    PublicApplicationSubmit,
    PublicApplicationResponse,
)
from app.core.security import verify_foster_form_token
from app.services.foster_service import update_foster_availability

router = APIRouter()


@router.get("/foster-form/{token}", response_model=FosterSchema)
async def get_foster_form(token: str, db: AsyncSession = Depends(get_db)):
    """Get foster information for profile form (public endpoint with signed token)."""
    foster_id = verify_foster_form_token(token)

    if not foster_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    stmt = select(Foster).where(Foster.id == foster_id)
    result = await db.execute(stmt)
    foster = result.scalar_one_or_none()

    if not foster:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Foster not found")

    return foster


@router.post("/foster-form/{token}", response_model=FosterSchema)
async def submit_foster_form(
    token: str,
    form_data: FosterProfileFormSubmit,
    db: AsyncSession = Depends(get_db),
):
    """Submit foster profile form (public endpoint with signed token)."""
    foster_id = verify_foster_form_token(token)

    if not foster_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    stmt = select(Foster).where(Foster.id == foster_id)
    result = await db.execute(stmt)
    foster = result.scalar_one_or_none()

    if not foster:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Foster not found")

    # Update foster profile
    foster.capacity_max = form_data.capacity_max
    foster.preferences = form_data.preferences
    foster.important_notes = form_data.important_notes
    foster.last_profile_update = datetime.utcnow()

    # Activate foster if they were pending
    if foster.foster_status == FosterStatus.PENDING:
        foster.foster_status = FosterStatus.ACTIVE

    await db.commit()

    # Recompute availability
    await update_foster_availability(db, foster.id)

    await db.refresh(foster)
    return foster


@router.post("/submit-application", response_model=PublicApplicationResponse)
async def submit_public_application(
    form_data: PublicApplicationSubmit,
    db: AsyncSession = Depends(get_db),
):
    """Submit a public foster or adoption application."""
    # Create application record
    # Convert answers to custom_questions format
    custom_questions = [
        {
            "order": idx + 1,
            "question": answer.question_text,
            "answer_json": answer.answer,
        }
        for idx, answer in enumerate(form_data.answers)
    ]

    # Generate a unique pawlytics_id for public submissions
    pawlytics_id = f"PUBLIC-{form_data.application_type.upper()}-{uuid.uuid4().hex[:12]}"

    application = Application(
        pawlytics_id=pawlytics_id,
        applicant_name=form_data.applicant_name,
        applicant_email=form_data.applicant_email,
        applicant_phone=form_data.applicant_phone,
        application_type=form_data.application_type.upper(),
        submitted_at=datetime.now(timezone.utc),
        custom_questions=custom_questions,
        pawlytics_payload={
            "source": "public_web_form",
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    db.add(application)
    await db.commit()
    await db.refresh(application)

    return PublicApplicationResponse(
        success=True,
        message=f"Thank you for your {form_data.application_type} application! We will review it and contact you soon.",
        application_id=application.id,
    )
