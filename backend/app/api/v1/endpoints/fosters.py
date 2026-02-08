from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.models.foster import Foster, FosterStatus, FosterAvailability
from app.schemas.foster import Foster as FosterSchema, FosterCreate, FosterUpdate
from app.api.deps import get_current_active_user, require_admin_or_coordinator
from app.core.audit import log_audit
from app.services.foster_service import update_foster_availability

router = APIRouter()


@router.get("/", response_model=List[FosterSchema])
async def list_fosters(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    skip: int = 0,
    limit: int = Query(100, le=500),
    foster_status: Optional[FosterStatus] = None,
    availability: Optional[FosterAvailability] = None,
):
    """List fosters with optional filters."""
    stmt = select(Foster).order_by(Foster.created_at.desc())

    if foster_status:
        stmt = stmt.where(Foster.foster_status == foster_status)
    if availability:
        stmt = stmt.where(Foster.availability == availability)

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    fosters = result.scalars().all()
    return fosters


@router.post("/", response_model=FosterSchema, status_code=status.HTTP_201_CREATED)
async def create_foster(
    foster_in: FosterCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_coordinator),
):
    """Create a new foster (Admin/Coordinator only)."""
    foster = Foster(**foster_in.model_dump())
    db.add(foster)
    await db.commit()
    await db.refresh(foster)

    # Update availability
    await update_foster_availability(db, foster.id)

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Foster",
        entity_id=foster.id,
        action="create",
        after_json={"name": foster.name, "email": foster.email},
    )

    await db.refresh(foster)
    return foster


@router.get("/{foster_id}", response_model=FosterSchema)
async def get_foster(
    foster_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get foster details."""
    stmt = select(Foster).where(Foster.id == foster_id)
    result = await db.execute(stmt)
    foster = result.scalar_one_or_none()

    if not foster:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Foster not found")

    return foster


@router.patch("/{foster_id}", response_model=FosterSchema)
async def update_foster(
    foster_id: int,
    foster_in: FosterUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update foster."""
    stmt = select(Foster).where(Foster.id == foster_id)
    result = await db.execute(stmt)
    foster = result.scalar_one_or_none()

    if not foster:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Foster not found")

    before_json = {
        "foster_status": foster.foster_status.value,
        "capacity_max": foster.capacity_max,
    }

    update_data = foster_in.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(foster, field, value)

    if "preferences" in update_data or "important_notes" in update_data or "capacity_max" in update_data:
        foster.last_profile_update = datetime.utcnow()

    await db.commit()

    # Update availability if status or capacity changed
    if "foster_status" in update_data or "capacity_max" in update_data:
        await update_foster_availability(db, foster.id)

    await db.refresh(foster)

    after_json = {
        "foster_status": foster.foster_status.value,
        "capacity_max": foster.capacity_max,
    }

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Foster",
        entity_id=foster.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    return foster
