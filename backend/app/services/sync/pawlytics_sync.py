from datetime import datetime
from typing import Dict, Any, Set, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.application import Application
from app.models.sync_status import SyncStatus
from app.services.pawlytics.client import PawlyticsClient
import logging

logger = logging.getLogger(__name__)

SYNC_KEY = "pawlytics_applications"


def normalize_application_type(app_type: str) -> str:
    """
    Normalize application type to consistent format.

    Pawlytics may return "ADOPTION" but we want to display "ADOPTION" for adopters.
    """
    if not app_type:
        return "Unknown"
    return app_type.upper()


def extract_second_choice(custom_questions: list) -> Optional[str]:
    """Extract second choice pet from question 3."""
    if not custom_questions or not isinstance(custom_questions, list):
        return None

    # Find question with order=3 or question text matching "second choice"
    for q in custom_questions:
        if not isinstance(q, dict):
            continue

        question_text = (q.get("question") or "").lower()
        order = q.get("order")

        # Check if this is question 3 or contains "second choice"
        if order == 3 or "second choice" in question_text:
            answer = q.get("answer_json")
            if answer:
                # Remove quotes and clean up
                if isinstance(answer, str):
                    answer = answer.strip().strip('"').strip()
                    # Only return if not empty or "none"
                    if answer and answer.lower() not in ["none", "n/a", "na", ""]:
                        return answer
            break

    return None


def extract_applicant_data(app_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract applicant data from Pawlytics application payload.
    Now uses flattened format from new PawlyticsClient.
    """
    custom_questions = app_data.get("custom_questions") or []
    second_choice = extract_second_choice(custom_questions)

    return {
        "applicant_name": app_data.get("applicant_name") or "Unknown",
        "applicant_email": app_data.get("applicant_email") or "",
        "applicant_phone": app_data.get("applicant_phone"),
        "applicant_city": app_data.get("applicant_city") or "",
        "applicant_state": app_data.get("applicant_state") or "",
        "applicant_postal_code": app_data.get("applicant_postal_code") or "",
        "pet_name": app_data.get("pet_name"),
        "second_choice": second_choice,
        "custom_questions": custom_questions,
    }


async def sync_applications(db: AsyncSession, days_back: int = 30) -> dict:
    """
    Sync applications from Pawlytics API.

    Fetches both FOSTER and ADOPTION applications based on configuration.
    Filters by allowed statuses similar to the GAS script logic.

    Args:
        db: Database session
        days_back: Number of days to look back for applications (default: 30)

    Returns:
        Dictionary with sync results: {success: bool, synced_count: int, error: str|None}
    """
    from app.models.application_status import ApplicationStatus

    pawlytics = PawlyticsClient()

    # Get sync status
    stmt = select(SyncStatus).where(SyncStatus.sync_key == SYNC_KEY)
    result = await db.execute(stmt)
    sync_status = result.scalar_one_or_none()

    if not sync_status:
        # Create initial sync status
        sync_status = SyncStatus(sync_key=SYNC_KEY, is_running=False)
        db.add(sync_status)
        await db.commit()
        await db.refresh(sync_status)

    # Check if sync is already running
    if sync_status.is_running:
        logger.warning("Sync already in progress, skipping")
        return {"success": False, "synced_count": 0, "error": "Sync already in progress"}

    # Mark sync as running
    from datetime import timezone
    sync_status.is_running = True
    sync_status.last_sync_attempt = datetime.now(timezone.utc)
    await db.commit()

    try:
        # Fetch applications from the last N days
        from datetime import timedelta, timezone
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
        logger.info(f"Syncing applications from the last {days_back} days (since {cutoff_date})")

        # Fetch all applications (Pawlytics API doesn't support date filtering)
        applications = await pawlytics.get_all_applications_by_types(since=None)

        # Get or create "New" status
        new_status_stmt = select(ApplicationStatus).where(ApplicationStatus.name == "New")
        new_status_result = await db.execute(new_status_stmt)
        new_status = new_status_result.scalar_one_or_none()

        if not new_status:
            logger.info("Creating 'New' application status")
            new_status = ApplicationStatus(
                name="New",
                description="Newly synced application from Pawlytics",
                color="#3B82F6",  # Blue color
                order=0
            )
            db.add(new_status)
            await db.commit()
            await db.refresh(new_status)

        synced_count = 0
        skipped_count = 0
        seen_ids: Set[str] = set()

        for app_data in applications:
            # Get Pawlytics ID (client now returns it as "id")
            pawlytics_id = app_data.get("id")
            if not pawlytics_id:
                continue

            pawlytics_id = str(pawlytics_id)

            # Dedupe within this sync batch
            if pawlytics_id in seen_ids:
                continue
            seen_ids.add(pawlytics_id)

            # Check if application status is in allowed list
            if not PawlyticsClient.should_sync_application(app_data):
                skipped_count += 1
                continue

            # Check if application already exists
            stmt = select(Application).where(Application.pawlytics_id == pawlytics_id)
            result = await db.execute(stmt)
            existing_app = result.scalar_one_or_none()

            # Extract applicant data
            applicant_data = extract_applicant_data(app_data)

            # Get application type (client now returns it as "type")
            app_type = normalize_application_type(app_data.get("type", "Unknown"))

            # Parse created_at (client returns it as "created_at")
            submitted_at_str = app_data.get("created_at")
            try:
                if submitted_at_str:
                    # Handle various date formats (ensure timezone-aware)
                    submitted_at = datetime.fromisoformat(submitted_at_str.replace("Z", "+00:00"))
                    if submitted_at.tzinfo is None:
                        submitted_at = submitted_at.replace(tzinfo=timezone.utc)
                else:
                    submitted_at = datetime.now(timezone.utc)
            except (ValueError, AttributeError):
                submitted_at = datetime.now(timezone.utc)

            # Filter by date - only sync applications from last N days
            if submitted_at < cutoff_date:
                skipped_count += 1
                continue

            if existing_app:
                # Update existing application payload
                existing_app.pawlytics_payload = app_data.get("raw", app_data)  # Store raw data
                existing_app.updated_at = datetime.now(timezone.utc)
                # Update applicant info in case it changed
                existing_app.applicant_name = applicant_data["applicant_name"]
                existing_app.applicant_email = applicant_data["applicant_email"]
                existing_app.applicant_phone = applicant_data["applicant_phone"]
                existing_app.application_type = app_type
                existing_app.applying_for = applicant_data["pet_name"]
                existing_app.second_choice = applicant_data["second_choice"]
                existing_app.custom_questions = applicant_data["custom_questions"]
            else:
                # Create new application with "New" status
                # Use "raw" field from client for full payload
                new_app = Application(
                    pawlytics_id=pawlytics_id,
                    applicant_name=applicant_data["applicant_name"],
                    applicant_email=applicant_data["applicant_email"],
                    applicant_phone=applicant_data["applicant_phone"],
                    application_type=app_type,
                    submitted_at=submitted_at,
                    applying_for=applicant_data["pet_name"],
                    second_choice=applicant_data["second_choice"],
                    custom_questions=applicant_data["custom_questions"],
                    pawlytics_payload=app_data.get("raw", app_data),  # Store raw data
                    custom_status_id=new_status.id,  # Set to "New" status
                )
                db.add(new_app)

            synced_count += 1

        await db.commit()

        # Update sync status
        sync_status.last_successful_sync = datetime.now(timezone.utc)
        sync_status.is_running = False
        sync_status.error_message = None
        await db.commit()

        logger.info(
            f"Successfully synced {synced_count} applications from Pawlytics "
            f"(skipped {skipped_count} with excluded statuses)"
        )
        return {"success": True, "synced_count": synced_count, "error": None}

    except Exception as e:
        logger.error(f"Error syncing applications: {e}")

        # Update sync status with error
        sync_status.is_running = False
        sync_status.error_message = str(e)[:1000]
        await db.commit()

        return {"success": False, "synced_count": 0, "error": str(e)}
