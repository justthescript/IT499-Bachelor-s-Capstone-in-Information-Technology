import uuid
from typing import List, Optional, Literal
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
import csv
import io

from app.db.session import get_db
from app.models.pet import Pet, PetEvent
from app.models.application import Application
from app.models.user import User
from app.schemas.pet import (
    Pet as PetSchema,
    PetCreate,
    PetUpdate,
    PetWithEvents,
    PetEvent as PetEventSchema,
    PetEventCreate,
    PetEventUpdate,
    BulkPetUpdate,
)
from app.schemas.application import ApplicationList
from app.api.deps import get_current_active_user, require_coordinator
from app.core.audit import log_audit

router = APIRouter()


@router.get("/", response_model=List[PetSchema])
async def list_pets(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    species: Optional[str] = None,
    breed: Optional[str] = None,
    location: Optional[str] = None,
    min_age_months: Optional[int] = None,
    max_age_months: Optional[int] = None,
    sort_by: Optional[Literal["name", "created_at", "status", "location"]] = "created_at",
    sort_order: Optional[Literal["asc", "desc"]] = "desc",
):
    """List all pets with optional filters."""
    stmt = select(Pet)

    # Apply search filter
    if search:
        search_pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                Pet.name.ilike(search_pattern),
                Pet.breed.ilike(search_pattern),
                Pet.internal_id.ilike(search_pattern),
            )
        )

    # Apply filters
    if status_filter:
        stmt = stmt.where(func.upper(Pet.status) == status_filter.upper())
    if species:
        stmt = stmt.where(func.upper(Pet.species) == species.upper())
    if breed:
        stmt = stmt.where(Pet.breed.ilike(f"%{breed}%"))
    if location:
        stmt = stmt.where(Pet.location.ilike(f"%{location}%"))

    # Age filter based on estimated_birth_date
    if min_age_months is not None or max_age_months is not None:
        from datetime import date, timedelta
        today = date.today()
        if max_age_months is not None:
            # Pet should be at least this old
            min_birth_date = today - timedelta(days=max_age_months * 30)
            stmt = stmt.where(Pet.estimated_birth_date <= min_birth_date)
        if min_age_months is not None:
            # Pet should be at most this old
            max_birth_date = today - timedelta(days=min_age_months * 30)
            stmt = stmt.where(Pet.estimated_birth_date >= max_birth_date)

    # Apply sorting
    sort_column = getattr(Pet, sort_by, Pet.created_at)
    if sort_order == "desc":
        stmt = stmt.order_by(sort_column.desc())
    else:
        stmt = stmt.order_by(sort_column.asc())

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    pets = result.scalars().all()
    return pets


@router.get("/statuses")
async def get_pet_statuses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get distinct pet statuses."""
    stmt = select(Pet.status).distinct()
    result = await db.execute(stmt)
    statuses = [row[0] for row in result.fetchall()]
    return statuses


@router.get("/locations")
async def get_pet_locations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get distinct pet locations."""
    stmt = select(Pet.location).distinct().where(Pet.location.isnot(None))
    result = await db.execute(stmt)
    locations = [row[0] for row in result.fetchall() if row[0]]
    return locations


@router.get("/breeds")
async def get_pet_breeds(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get distinct pet breeds."""
    stmt = select(Pet.breed).distinct().where(Pet.breed.isnot(None))
    result = await db.execute(stmt)
    breeds = [row[0] for row in result.fetchall() if row[0]]
    return breeds


@router.post("/", response_model=PetSchema, status_code=status.HTTP_201_CREATED)
async def create_pet(
    pet_in: PetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Create a new pet (Coordinator+ only)."""
    # Generate pawlytics_id if not provided
    pawlytics_id = pet_in.pawlytics_id or f"manual-{uuid.uuid4().hex[:12]}"

    # Check if pawlytics_id already exists
    stmt = select(Pet).where(Pet.pawlytics_id == pawlytics_id)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pet with this ID already exists"
        )

    new_pet = Pet(
        pawlytics_id=pawlytics_id,
        internal_id=pet_in.internal_id,
        name=pet_in.name,
        species=pet_in.species,
        breed=pet_in.breed,
        color=pet_in.color,
        description=pet_in.description,
        special_needs=pet_in.special_needs,
        gender=pet_in.gender,
        weight_lbs=pet_in.weight_lbs,
        altered=pet_in.altered,
        mixed=pet_in.mixed,
        estimated_birth_date=pet_in.estimated_birth_date,
        good_with_cats=pet_in.good_with_cats,
        good_with_dogs=pet_in.good_with_dogs,
        good_with_children=pet_in.good_with_children,
        housetrained=pet_in.housetrained,
        needs_experienced_adopter=pet_in.needs_experienced_adopter,
        status=pet_in.status,
        adoption_fee_amount=pet_in.adoption_fee_amount,
        adoption_fee_currency=pet_in.adoption_fee_currency,
        location=pet_in.location,
        images=pet_in.images,
        pawlytics_payload=pet_in.pawlytics_payload,
    )
    db.add(new_pet)
    await db.commit()
    await db.refresh(new_pet)

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Pet",
        entity_id=new_pet.id,
        action="create",
        after_json={"name": new_pet.name, "status": new_pet.status},
    )

    return new_pet


@router.post("/bulk-import")
async def bulk_import_pets(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Bulk import pets from CSV file (Coordinator+ only)."""
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV files are supported"
        )

    content = await file.read()
    decoded = content.decode('utf-8')
    reader = csv.DictReader(io.StringIO(decoded))

    created_count = 0
    errors = []

    for row_num, row in enumerate(reader, start=2):  # Start at 2 to account for header
        try:
            pawlytics_id = row.get('pawlytics_id') or f"import-{uuid.uuid4().hex[:12]}"

            # Check if already exists
            stmt = select(Pet).where(Pet.pawlytics_id == pawlytics_id)
            result = await db.execute(stmt)
            if result.scalar_one_or_none():
                errors.append(f"Row {row_num}: Pet with ID {pawlytics_id} already exists")
                continue

            new_pet = Pet(
                pawlytics_id=pawlytics_id,
                internal_id=row.get('internal_id'),
                name=row.get('name', 'Unknown'),
                species=row.get('species', 'Dog'),
                breed=row.get('breed'),
                color=row.get('color'),
                description=row.get('description'),
                special_needs=row.get('special_needs'),
                gender=row.get('gender'),
                weight_lbs=float(row['weight_lbs']) if row.get('weight_lbs') else None,
                status=row.get('status', 'Available'),
                location=row.get('location'),
                images=[],
                pawlytics_payload={},
            )
            db.add(new_pet)
            created_count += 1
        except Exception as e:
            errors.append(f"Row {row_num}: {str(e)}")

    await db.commit()

    return {
        "created": created_count,
        "errors": errors,
        "message": f"Successfully imported {created_count} pets"
    }


@router.get("/export")
async def export_pets(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    status_filter: Optional[str] = Query(None, alias="status"),
):
    """Export pets to CSV format."""
    from fastapi.responses import StreamingResponse

    stmt = select(Pet)
    if status_filter:
        stmt = stmt.where(func.upper(Pet.status) == status_filter.upper())
    stmt = stmt.order_by(Pet.name)

    result = await db.execute(stmt)
    pets = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow([
        'id', 'pawlytics_id', 'internal_id', 'name', 'species', 'breed',
        'color', 'gender', 'weight_lbs', 'status', 'location',
        'estimated_birth_date', 'special_needs', 'description'
    ])

    # Write data
    for pet in pets:
        writer.writerow([
            pet.id, pet.pawlytics_id, pet.internal_id, pet.name, pet.species,
            pet.breed, pet.color, pet.gender, pet.weight_lbs, pet.status,
            pet.location, pet.estimated_birth_date, pet.special_needs, pet.description
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=pets_export.csv"}
    )


@router.post("/bulk-update")
async def bulk_update_pets(
    bulk_update: BulkPetUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Bulk update or delete pets (Coordinator+ only)."""
    if not bulk_update.pet_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No pets selected")

    stmt = select(Pet).where(Pet.id.in_(bulk_update.pet_ids))
    result = await db.execute(stmt)
    pets = result.scalars().all()

    if bulk_update.action == "delete":
        for pet in pets:
            await log_audit(
                db=db,
                user_id=current_user.id,
                entity_type="Pet",
                entity_id=pet.id,
                action="delete",
                before_json={"name": pet.name, "status": pet.status},
            )
            await db.delete(pet)
        await db.commit()
        return {"message": f"Deleted {len(pets)} pets"}

    # Update action
    updated_count = 0
    for pet in pets:
        before_json = {"status": pet.status, "location": pet.location}

        if bulk_update.status:
            pet.status = bulk_update.status
        if bulk_update.location:
            pet.location = bulk_update.location

        after_json = {"status": pet.status, "location": pet.location}

        await log_audit(
            db=db,
            user_id=current_user.id,
            entity_type="Pet",
            entity_id=pet.id,
            action="bulk_update",
            before_json=before_json,
            after_json=after_json,
        )
        updated_count += 1

    await db.commit()
    return {"message": f"Updated {updated_count} pets"}


@router.get("/{pet_id}/applications", response_model=List[ApplicationList])
async def get_pet_applications(
    pet_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get all applications that reference this pet (in applying_for or second_choice)."""
    # First get the pet to get its name
    pet_stmt = select(Pet).where(Pet.id == pet_id)
    pet_result = await db.execute(pet_stmt)
    pet = pet_result.scalar_one_or_none()

    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found")

    # Find all applications that reference this pet by name
    stmt = (
        select(Application)
        .options(
            selectinload(Application.custom_status),
            selectinload(Application.assigned_user)
        )
        .where(
            or_(
                Application.applying_for.ilike(f"%{pet.name}%"),
                Application.second_choice.ilike(f"%{pet.name}%")
            )
        )
        .order_by(Application.submitted_at.desc())
    )

    result = await db.execute(stmt)
    applications = result.scalars().all()
    return applications


@router.get("/{pet_id}", response_model=PetWithEvents)
async def get_pet(
    pet_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a pet by ID with its events."""
    stmt = select(Pet).where(Pet.id == pet_id).options(selectinload(Pet.events))
    result = await db.execute(stmt)
    pet = result.scalar_one_or_none()

    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found")

    return pet


@router.patch("/{pet_id}", response_model=PetSchema)
async def update_pet(
    pet_id: int,
    pet_in: PetUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Update a pet (Coordinator+ only)."""
    stmt = select(Pet).where(Pet.id == pet_id)
    result = await db.execute(stmt)
    pet = result.scalar_one_or_none()

    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found")

    before_json = {"name": pet.name, "status": pet.status, "location": pet.location}

    update_data = pet_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(pet, field, value)

    await db.commit()
    await db.refresh(pet)

    after_json = {"name": pet.name, "status": pet.status, "location": pet.location}

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Pet",
        entity_id=pet.id,
        action="update",
        before_json=before_json,
        after_json=after_json,
    )

    return pet


@router.delete("/{pet_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pet(
    pet_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Delete a pet (Coordinator+ only)."""
    stmt = select(Pet).where(Pet.id == pet_id)
    result = await db.execute(stmt)
    pet = result.scalar_one_or_none()

    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found")

    await log_audit(
        db=db,
        user_id=current_user.id,
        entity_type="Pet",
        entity_id=pet.id,
        action="delete",
        before_json={"name": pet.name, "status": pet.status},
    )

    await db.delete(pet)
    await db.commit()

    return None


# Pet Events endpoints

@router.get("/{pet_id}/events", response_model=List[PetEventSchema])
async def list_pet_events(
    pet_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    include_completed: bool = True,
):
    """List events for a pet."""
    stmt = select(PetEvent).where(PetEvent.pet_id == pet_id)
    if not include_completed:
        stmt = stmt.where(PetEvent.is_completed == False)
    stmt = stmt.order_by(PetEvent.event_date)

    result = await db.execute(stmt)
    events = result.scalars().all()
    return events


@router.post("/{pet_id}/events", response_model=PetEventSchema, status_code=status.HTTP_201_CREATED)
async def create_pet_event(
    pet_id: int,
    event_in: PetEventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Create an event for a pet (Coordinator+ only)."""
    # Verify pet exists
    stmt = select(Pet).where(Pet.id == pet_id)
    result = await db.execute(stmt)
    pet = result.scalar_one_or_none()
    if not pet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found")

    new_event = PetEvent(
        pet_id=pet_id,
        title=event_in.title,
        description=event_in.description,
        event_type=event_in.event_type,
        event_date=event_in.event_date,
        reminder_date=event_in.reminder_date,
    )
    db.add(new_event)
    await db.commit()
    await db.refresh(new_event)

    return new_event


@router.patch("/{pet_id}/events/{event_id}", response_model=PetEventSchema)
async def update_pet_event(
    pet_id: int,
    event_id: int,
    event_in: PetEventUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Update a pet event (Coordinator+ only)."""
    stmt = select(PetEvent).where(PetEvent.id == event_id, PetEvent.pet_id == pet_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    update_data = event_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(event, field, value)

    await db.commit()
    await db.refresh(event)

    return event


@router.delete("/{pet_id}/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pet_event(
    pet_id: int,
    event_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_coordinator),
):
    """Delete a pet event (Coordinator+ only)."""
    stmt = select(PetEvent).where(PetEvent.id == event_id, PetEvent.pet_id == pet_id)
    result = await db.execute(stmt)
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")

    await db.delete(event)
    await db.commit()

    return None
