from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, or_, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.user import User
from app.models.application import Application
from app.models.application_status import ApplicationStatus
from app.models.foster import Foster, FosterStatus
from app.schemas.application import (
    Application as ApplicationSchema,
    ApplicationUpdate,
    ApplicationList,
    ApplicationCounts,
    BulkApplicationUpdate,
)
from app.api.deps import get_current_active_user, require_admin_or_coordinator
from app.core.audit import log_audit
from app.services.task_service import create_tasks_from_templates
from app.core.security import create_foster_form_token
from app.services.email.service import EmailService

router = APIRouter()


@router.get("/counts", response_model=ApplicationCounts)
async def get_application_counts(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    status_id: Optional[int] = None,
    search: Optional[str] = None,
):
    """Get counts of applications by type."""
    # Base query conditions
    conditions = []
    if status_id:
        conditions.append(Application.custom_status_id == status_id)
    if search:
        search_term = f"%{search}%"
        conditions.append(
            or_(
                Application.applicant_name.ilike(search_term),
                Application.applicant_email.ilike(search_term),
                Application.pawlytics_id.ilike(search_term),
            )
        )

    # Total count
    total_stmt = select(func.count(Application.id))
    if conditions:
        total_stmt = total_stmt.where(and_(*conditions))
    total_result = await db.execute(total_stmt)
    total = total_result.scalar() or 0

    # Foster count - case insensitive
    foster_stmt = select(func.count(Application.id)).where(
        func.upper(Application.application_type) == "FOSTER"
    )
    if conditions:
        foster_stmt = foster_stmt.where(and_(*conditions))
    foster_result = await db.execute(foster_stmt)
    foster = foster_result.scalar() or 0

    # Adoption count - case insensitive
    adoption_stmt = select(func.count(Application.id)).where(
        func.upper(Application.application_type) == "ADOPTION"
    )
    if conditions:
        adoption_stmt = adoption_stmt.where(and_(*conditions))
    adoption_result = await db.execute(adoption_stmt)
    adoption = adoption_result.scalar() or 0

    return ApplicationCounts(total=total, foster=foster, adoption=adoption)


@router.get("/", response_model=List[ApplicationList])
async def list_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    skip: int = 0,
    limit: int = Query(100, le=500),
    status_id: Optional[int] = None,
    assigned_user_id: Optional[int] = None,
    application_type: Optional[str] = None,
    search: Optional[str] = None,
    pet_name: Optional[str] = None,
    pet_name_2: Optional[str] = None,
):
    """List applications with optional filters."""
    stmt = (
        select(Application)
        .options(selectinload(Application.custom_status), selectinload(Application.assigned_user))
        .order_by(Application.submitted_at.desc())
    )

    if status_id:
        stmt = stmt.where(Application.custom_status_id == status_id)
    if assigned_user_id:
        stmt = stmt.where(Application.assigned_user_id == assigned_user_id)
    if application_type:
        # Case-insensitive comparison for application type
        stmt = stmt.where(func.upper(Application.application_type) == application_type.upper())
    if search:
        search_term = f"%{search}%"
        stmt = stmt.where(
            or_(
                Application.applicant_name.ilike(search_term),
                Application.applicant_email.ilike(search_term),
                Application.pawlytics_id.ilike(search_term),
            )
        )
    # Filter by pet name (searches both applying_for and second_choice fields)
    if pet_name:
        stmt = stmt.where(
            or_(
                Application.applying_for.ilike(f"%{pet_name}%"),
                Application.second_choice.ilike(f"%{pet_name}%")
            )
        )
    if pet_name_2:
        # Kept for backward compatibility but not used in frontend
        stmt = stmt.where(Application.second_choice.ilike(f"%{pet_name_2}%"))

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    applications = result.scalars().all()
    return applications


@router.get("/pet-names")
async def get_unique_pet_names(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get unique pet names from pets database for filter dropdown."""
    from app.models.pet import Pet

    # Query all pet names from the pets table
    stmt = select(Pet.name).order_by(Pet.name)
    result = await db.execute(stmt)
    pet_names = [row[0] for row in result.all()]

    return {
        "pet_names": pet_names,
    }


@router.post("/bulk-update")
async def bulk_update_applications(
    bulk_update: BulkApplicationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_or_coordinator),
):
    """Bulk update multiple applications (status, assignment, archive, delete)."""
    updated_count = 0
    deleted_count = 0

    for app_id in bulk_update.application_ids:
        stmt = select(Application).where(Application.id == app_id)
        result = await db.execute(stmt)
        application = result.scalar_one_or_none()

        if not application:
            continue

        if bulk_update.action == "delete":
            await db.delete(application)
            await log_audit(
                db=db,
                user_id=current_user.id,
                entity_type="Application",
                entity_id=app_id,
                action="delete",
                before_json={"id": app_id, "applicant_name": application.applicant_name},
            )
            deleted_count += 1
        else:
            before_json = {
                "custom_status_id": application.custom_status_id,
                "assigned_user_id": application.assigned_user_id,
            }

            old_status_id = application.custom_status_id

            if bulk_update.custom_status_id is not None:
                application.custom_status_id = bulk_update.custom_status_id
            if bulk_update.assigned_user_id is not None:
                application.assigned_user_id = bulk_update.assigned_user_id

            after_json = {
                "custom_status_id": application.custom_status_id,
                "assigned_user_id": application.assigned_user_id,
            }

            await log_audit(
                db=db,
                user_id=current_user.id,
                entity_type="Application",
                entity_id=app_id,
                action="bulk_update",
                before_json=before_json,
                after_json=after_json,
            )

            # If status changed, create tasks from templates
            if application.custom_status_id and application.custom_status_id != old_status_id:
                await create_tasks_from_templates(db, application.id, application.custom_status_id)

            updated_count += 1

    await db.commit()

    return {
        "success": True,
        "updated_count": updated_count,
        "deleted_count": deleted_count,
    }


@router.get("/{application_id}", response_model=ApplicationSchema)
async def get_application(
    application_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get application details."""
    stmt = (
        select(Application)
        .options(selectinload(Application.custom_status), selectinload(Application.assigned_user))
        .where(Application.id == application_id)
    )
    result = await db.execute(stmt)
    application = result.scalar_one_or_none()

    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    return application


@router.patch("/{application_id}", response_model=ApplicationSchema)
async def update_application(
    application_id: int,
    application_in: ApplicationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update application."""
    stmt = (
        select(Application)
        .options(selectinload(Application.custom_status), selectinload(Application.assigned_user))
        .where(Application.id == application_id)
    )
    result = await db.execute(stmt)
    application = result.scalar_one_or_none()

    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    before_json = {
        "custom_status_id": application.custom_status_id,
        "assigned_user_id": application.assigned_user_id,
        "scorecard_vet_check": application.scorecard_vet_check,
        "scorecard_reference_1": application.scorecard_reference_1,
        "scorecard_reference_2": application.scorecard_reference_2,
        "scorecard_virtual_home_visit": application.scorecard_virtual_home_visit,
    }

    old_status_id = application.custom_status_id
    update_data = application_in.model_dump(exclude_unset=True)

    # Track scorecard changes for specific audit logs
    scorecard_changes = {}
    scorecard_fields = ["scorecard_vet_check", "scorecard_reference_1", "scorecard_reference_2", "scorecard_virtual_home_visit"]
    for field in scorecard_fields:
        if field in update_data and update_data[field] != getattr(application, field):
            scorecard_changes[field] = {
                "before": getattr(application, field),
                "after": update_data[field],
                "user": current_user.full_name,
            }

    for field, value in update_data.items():
        setattr(application, field, value)

    await db.commit()
    await db.refresh(application)

    after_json = {
        "custom_status_id": application.custom_status_id,
        "assigned_user_id": application.assigned_user_id,
        "scorecard_vet_check": application.scorecard_vet_check,
        "scorecard_reference_1": application.scorecard_reference_1,
        "scorecard_reference_2": application.scorecard_reference_2,
        "scorecard_virtual_home_visit": application.scorecard_virtual_home_visit,
    }

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Application",
        entity_id=application.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    # Log specific scorecard changes
    for field, change_info in scorecard_changes.items():
        await log_audit(
            db=db,
            user_id=current_user.id,
            entity_type="Application",
            entity_id=application.id,
            action=f"scorecard_{field}",
            before_json={"value": change_info["before"]},
            after_json={"value": change_info["after"], "changed_by": change_info["user"]},
        )

    # If status changed, create tasks from templates
    if application.custom_status_id and application.custom_status_id != old_status_id:
        await create_tasks_from_templates(db, application.id, application.custom_status_id)

        # If foster application status changed to "Approved", create foster profile and send email
        if application.application_type.upper() == "FOSTER":
            # Load the custom_status to check the name
            stmt_status = select(ApplicationStatus).where(ApplicationStatus.id == application.custom_status_id)
            result_status = await db.execute(stmt_status)
            status = result_status.scalar_one_or_none()

            if status and status.name.lower() == "approved":
                # Check if foster already exists for this application
                stmt_foster = select(Foster).where(Foster.application_id == application_id)
                result_foster = await db.execute(stmt_foster)
                existing_foster = result_foster.scalar_one_or_none()

                if not existing_foster:
                    # Create foster record with PENDING status
                    foster = Foster(
                        application_id=application_id,
                        name=application.applicant_name,
                        email=application.applicant_email,
                        phone=application.applicant_phone,
                        foster_status=FosterStatus.PENDING,
                        capacity_max=1,
                    )
                    db.add(foster)
                    await db.commit()
                    await db.refresh(foster)

                    await log_audit(
                        db=db,
                        user_id=current_user.id,
                        entity_type="Foster",
                        entity_id=foster.id,
                        action="create",
                        after_json={"name": foster.name, "email": foster.email, "application_id": application_id, "status": "Pending"},
                    )

                    # Generate and send foster profile form
                    form_token = create_foster_form_token(foster.id)
                    email_service = EmailService()

                    # For testing, send to specified email
                    test_email = "nateweaver94@gmail.com"
                    await email_service.send_foster_approval_email(
                        db=db, foster_email=test_email, foster_name=foster.name, form_token=form_token
                    )

    # Refresh and eagerly load relationships for response
    await db.refresh(application)
    stmt = (
        select(Application)
        .options(selectinload(Application.custom_status), selectinload(Application.assigned_user))
        .where(Application.id == application_id)
    )
    result = await db.execute(stmt)
    refreshed_application = result.scalar_one()

    return refreshed_application


