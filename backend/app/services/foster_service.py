from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.foster import Foster, FosterStatus, FosterAvailability
from app.models.assignment import Assignment, AssignmentStatus
import logging

logger = logging.getLogger(__name__)


async def compute_foster_availability(db: AsyncSession, foster: Foster) -> FosterAvailability:
    """
    Compute foster availability based on status and active assignments.

    Logic:
    - Unavailable if foster_status is not Active
    - Empty Foster if Active and capacity_current = 0
    - Available Foster if Active and 0 < capacity_current < capacity_max
    - At Capacity if Active and capacity_current >= capacity_max

    Args:
        db: Database session
        foster: Foster instance

    Returns:
        FosterAvailability enum value
    """
    if foster.foster_status != FosterStatus.ACTIVE:
        return FosterAvailability.UNAVAILABLE

    # Count active assignments
    stmt = select(func.count(Assignment.id)).where(
        Assignment.foster_id == foster.id, Assignment.status == AssignmentStatus.ACTIVE
    )
    result = await db.execute(stmt)
    capacity_current = result.scalar_one()

    if capacity_current == 0:
        return FosterAvailability.EMPTY_FOSTER
    elif capacity_current < foster.capacity_max:
        return FosterAvailability.AVAILABLE
    else:
        return FosterAvailability.AT_CAPACITY


async def update_foster_availability(db: AsyncSession, foster_id: int) -> None:
    """
    Update foster availability tag after assignment changes.

    Args:
        db: Database session
        foster_id: Foster ID to update
    """
    stmt = select(Foster).where(Foster.id == foster_id)
    result = await db.execute(stmt)
    foster = result.scalar_one_or_none()

    if not foster:
        logger.warning(f"Foster {foster_id} not found for availability update")
        return

    new_availability = await compute_foster_availability(db, foster)

    if foster.availability != new_availability:
        foster.availability = new_availability
        await db.commit()
        logger.info(f"Updated foster {foster_id} availability to {new_availability.value}")
