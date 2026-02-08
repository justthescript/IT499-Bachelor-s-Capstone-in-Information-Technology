from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.models.assignment import Assignment, AssignmentStatus
from app.models.task import TaskStatus
from app.schemas.assignment import Assignment as AssignmentSchema, AssignmentCreate, AssignmentUpdate
from app.api.deps import get_current_active_user, require_admin_or_coordinator
from app.core.audit import log_audit
from app.services.foster_service import update_foster_availability

router = APIRouter()


@router.get("/", response_model=List[AssignmentSchema])
async def list_assignments(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    foster_id: int = None,
    skip: int = 0,
    limit: int = 100,
):
    """List assignments, optionally filtered by foster."""
    stmt = select(Assignment).order_by(Assignment.created_at.desc())

    if foster_id:
        stmt = stmt.where(Assignment.foster_id == foster_id)

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    assignments = result.scalars().all()
    return assignments


@router.post("/", response_model=AssignmentSchema, status_code=status.HTTP_201_CREATED)
async def create_assignment(
    assignment_in: AssignmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_coordinator),
):
    """Create a new assignment and update foster availability."""
    assignment = Assignment(**assignment_in.model_dump())
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)

    # Update foster availability
    await update_foster_availability(db, assignment.foster_id)

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Assignment",
        entity_id=assignment.id,
        action="create",
        after_json={"foster_id": assignment.foster_id, "pet_id": assignment.pet_id, "status": assignment.status.value},
    )

    return assignment


@router.patch("/{assignment_id}", response_model=AssignmentSchema)
async def update_assignment(
    assignment_id: int,
    assignment_in: AssignmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update an assignment and recompute foster availability if status changed."""
    stmt = select(Assignment).where(Assignment.id == assignment_id)
    result = await db.execute(stmt)
    assignment = result.scalar_one_or_none()

    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")

    before_json = {"status": assignment.status.value}

    update_data = assignment_in.model_dump(exclude_unset=True)
    old_status = assignment.status

    for field, value in update_data.items():
        setattr(assignment, field, value)

    await db.commit()
    await db.refresh(assignment)

    # If status changed to completed or cancelled, update foster availability
    if old_status != assignment.status and assignment.status in [
        AssignmentStatus.COMPLETED,
        AssignmentStatus.CANCELLED,
    ]:
        await update_foster_availability(db, assignment.foster_id)

    after_json = {"status": assignment.status.value}

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Assignment",
        entity_id=assignment.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    return assignment
