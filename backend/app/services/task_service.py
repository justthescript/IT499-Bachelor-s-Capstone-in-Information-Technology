from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.task import Task, TaskStatus
from app.models.task_template import TaskTemplate
import logging

logger = logging.getLogger(__name__)


async def create_tasks_from_templates(
    db: AsyncSession, application_id: int, status_id: int
) -> int:
    """
    Create tasks for an application based on task templates for the given status.

    Args:
        db: Database session
        application_id: Application ID
        status_id: Application status ID that triggered the templates

    Returns:
        Number of tasks created
    """
    # Get task templates for this status
    stmt = select(TaskTemplate).where(TaskTemplate.trigger_status_id == status_id)
    result = await db.execute(stmt)
    templates = result.scalars().all()

    created_count = 0
    for template in templates:
        # Calculate due date if specified
        due_date = None
        if template.days_until_due is not None:
            due_date = datetime.utcnow().date() + timedelta(days=template.days_until_due)

        # Create task
        task = Task(
            application_id=application_id,
            title=template.task_title,
            description=template.task_description,
            due_date=due_date,
            status=TaskStatus.NOT_STARTED,
        )
        db.add(task)
        created_count += 1

    if created_count > 0:
        await db.commit()
        logger.info(f"Created {created_count} tasks for application {application_id}")

    return created_count
