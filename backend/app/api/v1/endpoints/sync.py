from fastapi import APIRouter, Depends, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db, AsyncSessionLocal
from app.models.user import User
from app.api.deps import require_admin_or_coordinator
from app.services.sync.pawlytics_sync import sync_applications
from app.services.sync.pets_sync import sync_pets
from app.services.pawlytics.client import PawlyticsClient

router = APIRouter()


async def run_application_sync(days_back: int):
    """Wrapper to create a new DB session for background sync."""
    async with AsyncSessionLocal() as db:
        try:
            await sync_applications(db, days_back)
        finally:
            await db.close()


async def run_pet_sync():
    """Wrapper to create a new DB session for background sync."""
    async with AsyncSessionLocal() as db:
        try:
            await sync_pets(db)
        finally:
            await db.close()


@router.post("/sync-now")
async def trigger_sync_now(
    days_back: int = Query(30, description="Number of days to look back for applications"),
    current_user: User = Depends(require_admin_or_coordinator),
):
    """
    Manually trigger Pawlytics application sync (Admin/Coordinator only).

    Args:
        days_back: Number of days to look back for applications (default: 30)
    """
    # Run sync directly with its own DB session
    async with AsyncSessionLocal() as db:
        result = await sync_applications(db, days_back)

    return {
        "message": f"Application sync completed",
        "status": "completed" if result.get("success") else "failed",
        "synced_count": result.get("synced_count", 0),
        "error": result.get("error")
    }


@router.post("/sync-pets")
async def trigger_pets_sync(
    current_user: User = Depends(require_admin_or_coordinator),
):
    """
    Manually trigger Pawlytics pets sync (Admin/Coordinator only).

    Syncs all pets from Pawlytics with comprehensive field data including:
    - Basic info (name, species, breed, color, gender, etc.)
    - Behavioral traits (good with cats/dogs/children, housetrained)
    - Medical info (altered, special needs, weight)
    - Adoption info (fee, status, location)
    - Images and events
    """
    # Run sync directly with its own DB session
    async with AsyncSessionLocal() as db:
        result = await sync_pets(db)

    return {
        "message": "Pet sync completed",
        "status": "completed" if result.get("success") else "failed",
        "synced_count": result.get("synced_count", 0),
        "error": result.get("error")
    }


@router.get("/health")
async def check_pawlytics_health():
    """Check if Pawlytics API is available."""
    client = PawlyticsClient()
    is_healthy = await client.health_check()

    return {"pawlytics_api": "healthy" if is_healthy else "unavailable", "healthy": is_healthy}
