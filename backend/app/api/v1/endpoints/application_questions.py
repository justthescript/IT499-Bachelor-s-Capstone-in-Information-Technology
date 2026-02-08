from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.models.application_question import ApplicationQuestion
from app.schemas.application_question import (
    ApplicationQuestion as ApplicationQuestionSchema,
    ApplicationQuestionCreate,
    ApplicationQuestionUpdate,
)
from app.api.deps import get_current_active_user, require_admin

router = APIRouter()


@router.get("/", response_model=List[ApplicationQuestionSchema])
async def get_questions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    application_type: str = Query(..., pattern="^(foster|adoption|foster_profile)$"),
    active_only: bool = True,
):
    """Get all questions for a specific application type."""
    stmt = select(ApplicationQuestion).where(
        ApplicationQuestion.application_type == application_type.upper()
    ).order_by(ApplicationQuestion.order)

    if active_only:
        stmt = stmt.where(ApplicationQuestion.is_active == True)

    result = await db.execute(stmt)
    questions = result.scalars().all()
    return questions


@router.get("/{question_id}", response_model=ApplicationQuestionSchema)
async def get_question(
    question_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a specific question."""
    stmt = select(ApplicationQuestion).where(ApplicationQuestion.id == question_id)
    result = await db.execute(stmt)
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    return question


@router.post("/", response_model=ApplicationQuestionSchema, status_code=status.HTTP_201_CREATED)
async def create_question(
    question_in: ApplicationQuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new application question (Admin only)."""
    question_data = question_in.model_dump()
    # Convert application_type to uppercase for consistency with enum
    question_data['application_type'] = question_data['application_type'].upper()

    question = ApplicationQuestion(**question_data)
    db.add(question)
    await db.commit()
    await db.refresh(question)
    return question


@router.patch("/{question_id}", response_model=ApplicationQuestionSchema)
async def update_question(
    question_id: int,
    question_in: ApplicationQuestionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Update an application question (Admin only)."""
    stmt = select(ApplicationQuestion).where(ApplicationQuestion.id == question_id)
    result = await db.execute(stmt)
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    update_data = question_in.model_dump(exclude_unset=True)

    # Convert application_type to uppercase if provided
    if 'application_type' in update_data:
        update_data['application_type'] = update_data['application_type'].upper()

    for field, value in update_data.items():
        setattr(question, field, value)

    await db.commit()
    await db.refresh(question)
    return question


@router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(
    question_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Delete an application question (Admin only)."""
    stmt = select(ApplicationQuestion).where(ApplicationQuestion.id == question_id)
    result = await db.execute(stmt)
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    await db.delete(question)
    await db.commit()
    return None
