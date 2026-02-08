from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date

from app.db.session import get_db
from app.models.user import User
from app.models.application import Application
from app.models.task import Task, TaskStatus
from app.models.foster import Foster, FosterAvailability
from app.models.application_status import ApplicationStatus
from app.api.deps import get_current_active_user

router = APIRouter()


@router.get("/kpis")
async def get_dashboard_kpis(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get dashboard KPIs."""
    # Applications by status
    stmt = (
        select(ApplicationStatus.name, func.count(Application.id))
        .outerjoin(Application, Application.custom_status_id == ApplicationStatus.id)
        .group_by(ApplicationStatus.id, ApplicationStatus.name)
        .order_by(ApplicationStatus.order)
    )
    result = await db.execute(stmt)
    applications_by_status = [{"status": row[0], "count": row[1]} for row in result.all()]

    # Overdue tasks count
    stmt = select(func.count(Task.id)).where(
        Task.status.in_([TaskStatus.NOT_STARTED, TaskStatus.IN_PROGRESS, TaskStatus.BLOCKED]),
        Task.due_date < date.today(),
    )
    result = await db.execute(stmt)
    overdue_tasks_count = result.scalar_one()

    # Active fosters by availability
    stmt = (
        select(Foster.availability, func.count(Foster.id))
        .group_by(Foster.availability)
    )
    result = await db.execute(stmt)
    fosters_by_availability = [{"availability": row[0].value, "count": row[1]} for row in result.all()]

    # Total applications
    stmt = select(func.count(Application.id))
    result = await db.execute(stmt)
    total_applications = result.scalar_one()

    # Total active fosters
    stmt = select(func.count(Foster.id)).where(Foster.availability != FosterAvailability.UNAVAILABLE)
    result = await db.execute(stmt)
    total_active_fosters = result.scalar_one()

    return {
        "applications_by_status": applications_by_status,
        "overdue_tasks_count": overdue_tasks_count,
        "fosters_by_availability": fosters_by_availability,
        "total_applications": total_applications,
        "total_active_fosters": total_active_fosters,
    }
