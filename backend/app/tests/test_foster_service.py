import pytest
from unittest.mock import AsyncMock, MagicMock
from app.models.foster import Foster, FosterStatus, FosterAvailability
from app.models.assignment import Assignment, AssignmentStatus
from app.services.foster_service import compute_foster_availability


@pytest.mark.asyncio
async def test_compute_foster_availability_unavailable():
    """Test foster availability computation when foster is not active."""
    db = AsyncMock()
    foster = Foster(
        id=1,
        name="Test Foster",
        email="test@example.com",
        foster_status=FosterStatus.VACATION,
        capacity_max=2,
        availability=FosterAvailability.UNAVAILABLE,
    )

    result = await compute_foster_availability(db, foster)
    assert result == FosterAvailability.UNAVAILABLE


@pytest.mark.asyncio
async def test_compute_foster_availability_empty():
    """Test foster availability computation when foster has no assignments."""
    db = AsyncMock()
    foster = Foster(
        id=1,
        name="Test Foster",
        email="test@example.com",
        foster_status=FosterStatus.ACTIVE,
        capacity_max=2,
        availability=FosterAvailability.EMPTY_FOSTER,
    )

    # Mock database query to return 0 active assignments
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 0
    db.execute.return_value = mock_result

    result = await compute_foster_availability(db, foster)
    assert result == FosterAvailability.EMPTY_FOSTER


@pytest.mark.asyncio
async def test_compute_foster_availability_available():
    """Test foster availability computation when foster has capacity."""
    db = AsyncMock()
    foster = Foster(
        id=1,
        name="Test Foster",
        email="test@example.com",
        foster_status=FosterStatus.ACTIVE,
        capacity_max=3,
        availability=FosterAvailability.AVAILABLE,
    )

    # Mock database query to return 1 active assignment
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 1
    db.execute.return_value = mock_result

    result = await compute_foster_availability(db, foster)
    assert result == FosterAvailability.AVAILABLE


@pytest.mark.asyncio
async def test_compute_foster_availability_at_capacity():
    """Test foster availability computation when foster is at capacity."""
    db = AsyncMock()
    foster = Foster(
        id=1,
        name="Test Foster",
        email="test@example.com",
        foster_status=FosterStatus.ACTIVE,
        capacity_max=2,
        availability=FosterAvailability.AT_CAPACITY,
    )

    # Mock database query to return 2 active assignments
    mock_result = MagicMock()
    mock_result.scalar_one.return_value = 2
    db.execute.return_value = mock_result

    result = await compute_foster_availability(db, foster)
    assert result == FosterAvailability.AT_CAPACITY
