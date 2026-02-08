from typing import List, Optional, Literal
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.task import Task, TaskStatus, TaskPriority
from app.models.application import Application
from app.schemas.task import Task as TaskSchema, TaskCreate, TaskUpdate, BulkTaskUpdate
from app.api.deps import get_current_active_user, require_admin_or_coordinator
from app.core.audit import log_audit

router = APIRouter()


@router.get("/", response_model=List[TaskSchema])
async def list_tasks(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    application_id: Optional[int] = None,
    pet_id: Optional[int] = None,
    owner_user_id: Optional[int] = None,
    owner_user_ids: Optional[str] = None,  # Comma-separated list of user IDs
    task_status: Optional[TaskStatus] = Query(None, alias="status"),
    priority: Optional[TaskPriority] = None,
    include_archived: bool = False,
    sort_by: Optional[Literal["newest", "oldest", "priority_high", "priority_low", "due_date"]] = "newest",
    skip: int = 0,
    limit: int = Query(100, le=500),
):
    """List tasks with optional filters and sorting."""
    stmt = select(Task)

    # Apply filters
    if not include_archived:
        stmt = stmt.where(Task.is_archived == False)
    if application_id:
        stmt = stmt.where(Task.application_id == application_id)
    if pet_id:
        stmt = stmt.where(Task.pet_id == pet_id)
    if owner_user_id:
        stmt = stmt.where(Task.owner_user_id == owner_user_id)
    if owner_user_ids:
        user_ids = [int(uid.strip()) for uid in owner_user_ids.split(",") if uid.strip()]
        if user_ids:
            stmt = stmt.where(Task.owner_user_id.in_(user_ids))
    if task_status:
        stmt = stmt.where(Task.status == task_status)
    if priority:
        stmt = stmt.where(Task.priority == priority)

    # Apply sorting
    priority_order = {
        TaskPriority.URGENT: 1,
        TaskPriority.HIGH: 2,
        TaskPriority.MEDIUM: 3,
        TaskPriority.LOW: 4,
    }

    if sort_by == "newest":
        stmt = stmt.order_by(Task.created_at.desc())
    elif sort_by == "oldest":
        stmt = stmt.order_by(Task.created_at.asc())
    elif sort_by == "priority_high":
        # Custom priority ordering (Urgent first)
        stmt = stmt.order_by(
            func.case(
                (Task.priority == TaskPriority.URGENT, 1),
                (Task.priority == TaskPriority.HIGH, 2),
                (Task.priority == TaskPriority.MEDIUM, 3),
                (Task.priority == TaskPriority.LOW, 4),
                else_=5
            ),
            Task.created_at.desc()
        )
    elif sort_by == "priority_low":
        # Low priority first
        stmt = stmt.order_by(
            func.case(
                (Task.priority == TaskPriority.LOW, 1),
                (Task.priority == TaskPriority.MEDIUM, 2),
                (Task.priority == TaskPriority.HIGH, 3),
                (Task.priority == TaskPriority.URGENT, 4),
                else_=5
            ),
            Task.created_at.desc()
        )
    elif sort_by == "due_date":
        stmt = stmt.order_by(Task.due_date.asc().nullslast(), Task.created_at.desc())
    else:
        stmt = stmt.order_by(Task.created_at.desc())

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    tasks = result.scalars().all()
    return tasks


@router.post("/", response_model=TaskSchema, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create a new task."""
    task_data = task_in.model_dump()
    task_data["created_by_user_id"] = current_user.id
    task = Task(**task_data)
    db.add(task)
    await db.commit()
    await db.refresh(task)

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Task",
        entity_id=task.id,
        action="create",
        after_json={"title": task.title, "application_id": task.application_id, "pet_id": task.pet_id},
    )

    return task


@router.post("/bulk-update")
async def bulk_update_tasks(
    bulk_update: BulkTaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Bulk update multiple tasks."""
    updated_count = 0
    deleted_count = 0
    archived_count = 0

    for task_id in bulk_update.task_ids:
        stmt = select(Task).where(Task.id == task_id)
        result = await db.execute(stmt)
        task = result.scalar_one_or_none()

        if not task:
            continue

        if bulk_update.action == "delete":
            await log_audit(
                db=db,
                user_id=current_user.id,
                entity_type="Task",
                entity_id=task_id,
                action="delete",
                before_json={"title": task.title},
            )
            await db.delete(task)
            deleted_count += 1
        elif bulk_update.action == "archive":
            task.is_archived = True
            await log_audit(
                db=db,
                user_id=current_user.id,
                entity_type="Task",
                entity_id=task_id,
                action="archive",
                after_json={"is_archived": True},
            )
            archived_count += 1
        else:
            before_json = {"status": task.status.value, "owner_user_id": task.owner_user_id, "priority": task.priority.value}
            old_status = task.status

            if bulk_update.status is not None:
                task.status = bulk_update.status
            if bulk_update.owner_user_id is not None:
                task.owner_user_id = bulk_update.owner_user_id
            if bulk_update.priority is not None:
                task.priority = bulk_update.priority

            # Set completed_at if status changed to completed
            if task.status == TaskStatus.COMPLETED and old_status != TaskStatus.COMPLETED:
                task.completed_at = datetime.utcnow()

            after_json = {"status": task.status.value, "owner_user_id": task.owner_user_id, "priority": task.priority.value}

            await log_audit(
                db=db,
                user_id=current_user.id,
                entity_type="Task",
                entity_id=task_id,
                action="bulk_update",
                before_json=before_json,
                after_json=after_json,
            )
            updated_count += 1

    await db.commit()

    return {
        "success": True,
        "updated_count": updated_count,
        "deleted_count": deleted_count,
        "archived_count": archived_count,
    }


@router.get("/{task_id}", response_model=TaskSchema)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a task by ID."""
    stmt = select(Task).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    return task


@router.patch("/{task_id}", response_model=TaskSchema)
async def update_task(
    task_id: int,
    task_in: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update a task. Can be edited by creator or admin."""
    stmt = select(Task).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    # Check permission: must be creator or admin
    from app.models.user import UserRole
    is_creator = task.created_by_user_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN

    if not (is_creator or is_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the task creator or admins can edit this task"
        )

    before_json = {"status": task.status.value, "priority": task.priority.value}

    update_data = task_in.model_dump(exclude_unset=True)
    old_status = task.status

    for field, value in update_data.items():
        setattr(task, field, value)

    # Set completed_at if status changed to completed
    if task.status == TaskStatus.COMPLETED and old_status != TaskStatus.COMPLETED:
        task.completed_at = datetime.utcnow()

    await db.commit()
    await db.refresh(task)

    after_json = {"status": task.status.value, "priority": task.priority.value}

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Task",
        entity_id=task.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a task."""
    stmt = select(Task).where(Task.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Task",
        entity_id=task.id,
        action="delete",
        before_json={"title": task.title},
    )

    await db.delete(task)
    await db.commit()
