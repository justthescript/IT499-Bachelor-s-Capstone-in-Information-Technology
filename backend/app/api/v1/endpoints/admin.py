from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.models.application_status import ApplicationStatus
from app.models.task_template import TaskTemplate
from app.schemas.application_status import (
    ApplicationStatus as ApplicationStatusSchema,
    ApplicationStatusCreate,
    ApplicationStatusUpdate,
)
from app.schemas.task_template import TaskTemplate as TaskTemplateSchema, TaskTemplateCreate
from app.api.deps import require_admin
from app.core.audit import log_audit

router = APIRouter()


# Application Statuses
@router.get("/statuses", response_model=List[ApplicationStatusSchema])
async def list_application_statuses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """List all application statuses (Admin only)."""
    stmt = select(ApplicationStatus).order_by(ApplicationStatus.order)
    result = await db.execute(stmt)
    statuses = result.scalars().all()
    return statuses


@router.post("/statuses", response_model=ApplicationStatusSchema, status_code=status.HTTP_201_CREATED)
async def create_application_status(
    status_in: ApplicationStatusCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new application status (Admin only)."""
    # Check for duplicate name
    stmt = select(ApplicationStatus).where(ApplicationStatus.name == status_in.name)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status with this name already exists")

    new_status = ApplicationStatus(**status_in.model_dump())
    db.add(new_status)
    await db.commit()
    await db.refresh(new_status)

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="ApplicationStatus",
        entity_id=new_status.id,
        action="create",
        after_json={"name": new_status.name, "order": new_status.order},
    )

    return new_status


@router.patch("/statuses/{status_id}", response_model=ApplicationStatusSchema)
async def update_application_status(
    status_id: int,
    status_in: ApplicationStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Update an application status (Admin only)."""
    stmt = select(ApplicationStatus).where(ApplicationStatus.id == status_id)
    result = await db.execute(stmt)
    app_status = result.scalar_one_or_none()

    if not app_status:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Status not found")

    before_json = {"name": app_status.name, "order": app_status.order, "is_closed": app_status.is_closed}

    update_data = status_in.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(app_status, field, value)

    await db.commit()
    await db.refresh(app_status)

    after_json = {"name": app_status.name, "order": app_status.order, "is_closed": app_status.is_closed}

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="ApplicationStatus",
        entity_id=app_status.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    return app_status


@router.delete("/statuses/{status_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application_status(
    status_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Delete an application status (Admin only)."""
    stmt = select(ApplicationStatus).where(ApplicationStatus.id == status_id)
    result = await db.execute(stmt)
    app_status = result.scalar_one_or_none()

    if not app_status:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Status not found")

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="ApplicationStatus",
        entity_id=app_status.id,
        action="delete",
        before_json={"name": app_status.name},
    )

    await db.delete(app_status)
    await db.commit()


# Task Templates
@router.get("/task-templates", response_model=List[TaskTemplateSchema])
async def list_task_templates(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """List all task templates (Admin only)."""
    stmt = select(TaskTemplate).order_by(TaskTemplate.created_at.desc())
    result = await db.execute(stmt)
    templates = result.scalars().all()
    return templates


@router.post("/task-templates", response_model=TaskTemplateSchema, status_code=status.HTTP_201_CREATED)
async def create_task_template(
    template_in: TaskTemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Create a new task template (Admin only)."""
    template = TaskTemplate(**template_in.model_dump())
    db.add(template)
    await db.commit()
    await db.refresh(template)

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="TaskTemplate",
        entity_id=template.id,
        action="create",
        after_json={"name": template.name, "trigger_status_id": template.trigger_status_id},
    )

    return template


@router.delete("/task-templates/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task_template(
    template_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Delete a task template (Admin only)."""
    stmt = select(TaskTemplate).where(TaskTemplate.id == template_id)
    result = await db.execute(stmt)
    template = result.scalar_one_or_none()

    if not template:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="TaskTemplate",
        entity_id=template.id,
        action="delete",
        before_json={"name": template.name},
    )

    await db.delete(template)
    await db.commit()
