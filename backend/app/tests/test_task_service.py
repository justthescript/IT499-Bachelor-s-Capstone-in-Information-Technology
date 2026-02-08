import pytest
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock
from app.models.task_template import TaskTemplate
from app.services.task_service import create_tasks_from_templates


@pytest.mark.asyncio
async def test_create_tasks_from_templates():
    """Test automatic task creation from templates."""
    db = AsyncMock()
    application_id = 100
    status_id = 3

    # Mock template data
    templates = [
        TaskTemplate(
            id=1,
            name="Template 1",
            trigger_status_id=status_id,
            task_title="Review application",
            task_description="Review the foster application",
            days_until_due=3,
        ),
        TaskTemplate(
            id=2,
            name="Template 2",
            trigger_status_id=status_id,
            task_title="Schedule interview",
            task_description=None,
            days_until_due=7,
        ),
    ]

    # Mock database query
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = templates
    db.execute.return_value = mock_result

    count = await create_tasks_from_templates(db, application_id, status_id)

    assert count == 2
    assert db.add.call_count == 2
    db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_create_tasks_from_templates_no_templates():
    """Test task creation when no templates exist."""
    db = AsyncMock()
    application_id = 100
    status_id = 3

    # Mock empty result
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    db.execute.return_value = mock_result

    count = await create_tasks_from_templates(db, application_id, status_id)

    assert count == 0
    db.add.assert_not_called()
    db.commit.assert_not_called()
