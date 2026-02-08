from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.models.foster_profile_question import FosterProfileQuestion
from app.schemas.foster_profile_question import (
    Question,
    QuestionCreate,
    QuestionUpdate,
)
from app.api.deps import get_current_active_user, require_admin

router = APIRouter()


@router.get("/", response_model=List[Question])
async def get_questions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    active_only: bool = True,
):
    """Get all foster profile questions."""
    stmt = select(FosterProfileQuestion).order_by(FosterProfileQuestion.order)
    if active_only:
        stmt = stmt.where(FosterProfileQuestion.is_active == True)

    result = await db.execute(stmt)
    questions = result.scalars().all()
    return questions


@router.get("/{question_id}", response_model=Question)
async def get_question(
    question_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a specific question."""
    stmt = select(FosterProfileQuestion).where(FosterProfileQuestion.id == question_id)
    result = await db.execute(stmt)
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    return question


@router.post("/", response_model=Question, status_code=status.HTTP_201_CREATED)
async def create_question(
    question_in: QuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new foster profile question (Admin only)."""
    question = FosterProfileQuestion(**question_in.model_dump())
    db.add(question)
    await db.commit()
    await db.refresh(question)
    return question


@router.patch("/{question_id}", response_model=Question)
async def update_question(
    question_id: int,
    question_in: QuestionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Update a foster profile question (Admin only)."""
    stmt = select(FosterProfileQuestion).where(FosterProfileQuestion.id == question_id)
    result = await db.execute(stmt)
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    update_data = question_in.model_dump(exclude_unset=True)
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
    """Delete a foster profile question (Admin only)."""
    stmt = select(FosterProfileQuestion).where(FosterProfileQuestion.id == question_id)
    result = await db.execute(stmt)
    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    await db.delete(question)
    await db.commit()
    return None
