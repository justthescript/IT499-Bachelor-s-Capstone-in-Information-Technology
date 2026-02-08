from datetime import datetime, timezone
from typing import Dict, Any, Set, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.pet import Pet, PetEvent
from app.models.sync_status import SyncStatus
from app.services.pawlytics.client import PawlyticsClient
import logging

logger = logging.getLogger(__name__)

SYNC_KEY = "pawlytics_pets"


def extract_breed(pet_data: Dict[str, Any]) -> Optional[str]:
    """Extract breed based on species from pet data."""
    species = pet_data.get("species", "").lower()

    breed_value = None
    if "dog" in species:
        breed_value = pet_data.get("breed_dog")
    elif "cat" in species:
        breed_value = pet_data.get("breed_cat")
    elif "rabbit" in species:
        breed_value = pet_data.get("breed_rabbit")
    elif "guinea" in species or "pig" in species:
        breed_value = pet_data.get("breed_guinea_pig")
    else:
        breed_value = pet_data.get("breed_small_animal")

    # Handle breed being a list (convert to comma-separated string)
    if isinstance(breed_value, list):
        breed_value = ", ".join(str(b) for b in breed_value if b)

    return breed_value if breed_value else None


def extract_location(pet_data: Dict[str, Any]) -> Optional[str]:
    """Extract location string from pet location data."""
    location_data = pet_data.get("location_data")
    if not location_data:
        return None

    # Check for foster location
    foster = location_data.get("foster")
    if foster:
        return "Foster Care"

    # Check for shelter unit
    shelter_unit = location_data.get("shelter_unit")
    if shelter_unit:
        return f"Shelter: {shelter_unit}"

    return None


def parse_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO date string to datetime, handling None and errors."""
    if not date_str:
        return None
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def parse_date_only(date_str: Optional[str]):
    """Parse ISO date string to date object (for birth dates)."""
    if not date_str:
        return None
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return dt.date()
    except (ValueError, AttributeError):
        return None


def extract_images(pet_data: Dict[str, Any]) -> list:
    """Extract image URLs from pet data."""
    images = pet_data.get("images", [])
    if not images:
        return []

    # Images might be strings or objects with URL properties
    image_urls = []
    for img in images:
        if isinstance(img, str):
            image_urls.append(img)
        elif isinstance(img, dict):
            url = img.get("url") or img.get("original_url")
            if url:
                image_urls.append(url)

    return image_urls


async def sync_pets(db: AsyncSession) -> dict:
    """
    Sync pets from Pawlytics API.

    Fetches all pets from the organization with comprehensive field data.

    Returns:
        Dictionary with sync results: {success: bool, synced_count: int, error: str|None}
    """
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
        logger.warning("Pet sync already in progress, skipping")
        return {"success": False, "synced_count": 0, "error": "Sync already in progress"}

    # Mark sync as running
    sync_status.is_running = True
    sync_status.last_sync_attempt = datetime.now(timezone.utc)
    await db.commit()

    try:
        # Fetch pets from Pawlytics
        since = sync_status.last_successful_sync
        pets = await pawlytics.get_pets(since=since)

        synced_count = 0
        seen_ids: Set[str] = set()

        for pet_data in pets:
            # Get Pawlytics ID
            pawlytics_id = pet_data.get("id")
            if not pawlytics_id:
                continue

            pawlytics_id = str(pawlytics_id)

            # Dedupe within this sync batch
            if pawlytics_id in seen_ids:
                continue
            seen_ids.add(pawlytics_id)

            # Check if pet already exists
            stmt = select(Pet).where(Pet.pawlytics_id == pawlytics_id)
            result = await db.execute(stmt)
            existing_pet = result.scalar_one_or_none()

            # Extract all pet fields
            name = pet_data.get("name", "Unknown")
            species = pet_data.get("species", "Dog")
            breed = extract_breed(pet_data)
            color_value = pet_data.get("color")
            # Handle color being a list (convert to comma-separated string)
            if isinstance(color_value, list):
                color = ", ".join(str(c) for c in color_value if c)
            else:
                color = color_value
            description = pet_data.get("description")
            special_needs = pet_data.get("special_needs")
            gender = pet_data.get("gender")
            weight_lbs = pet_data.get("weight_lbs")
            altered = pet_data.get("altered")
            mixed = pet_data.get("mixed")
            estimated_birth_date = parse_date_only(pet_data.get("estimated_birth_date"))
            good_with_cats = pet_data.get("good_with_cats")
            good_with_dogs = pet_data.get("good_with_dogs")
            good_with_children = pet_data.get("good_with_children")
            housetrained = pet_data.get("housetrained")
            needs_experienced_adopter = pet_data.get("needs_experienced_adopter")
            status = pet_data.get("organization_status") or pet_data.get("status") or "Available"
            internal_id = pet_data.get("internal_id")
            location = extract_location(pet_data)
            images = extract_images(pet_data)

            # Extract adoption fee
            adoption_fee_data = pet_data.get("adoption_fee", {})
            adoption_fee_amount = None
            adoption_fee_currency = "USD"
            if adoption_fee_data:
                adoption_fee_amount = adoption_fee_data.get("amount")
                adoption_fee_currency = adoption_fee_data.get("currency", "USD")

            if existing_pet:
                # Update existing pet
                existing_pet.name = name
                existing_pet.species = species
                existing_pet.breed = breed
                existing_pet.color = color
                existing_pet.description = description
                existing_pet.special_needs = special_needs
                existing_pet.gender = gender
                existing_pet.weight_lbs = weight_lbs
                existing_pet.altered = altered
                existing_pet.mixed = mixed
                existing_pet.estimated_birth_date = estimated_birth_date
                existing_pet.good_with_cats = good_with_cats
                existing_pet.good_with_dogs = good_with_dogs
                existing_pet.good_with_children = good_with_children
                existing_pet.housetrained = housetrained
                existing_pet.needs_experienced_adopter = needs_experienced_adopter
                existing_pet.status = status
                existing_pet.internal_id = internal_id
                existing_pet.location = location
                existing_pet.images = images
                existing_pet.adoption_fee_amount = adoption_fee_amount
                existing_pet.adoption_fee_currency = adoption_fee_currency
                existing_pet.pawlytics_payload = pet_data
                existing_pet.updated_at = datetime.now(timezone.utc)
            else:
                # Create new pet
                new_pet = Pet(
                    pawlytics_id=pawlytics_id,
                    internal_id=internal_id,
                    name=name,
                    species=species,
                    breed=breed,
                    color=color,
                    description=description,
                    special_needs=special_needs,
                    gender=gender,
                    weight_lbs=weight_lbs,
                    altered=altered,
                    mixed=mixed,
                    estimated_birth_date=estimated_birth_date,
                    good_with_cats=good_with_cats,
                    good_with_dogs=good_with_dogs,
                    good_with_children=good_with_children,
                    housetrained=housetrained,
                    needs_experienced_adopter=needs_experienced_adopter,
                    status=status,
                    location=location,
                    images=images,
                    adoption_fee_amount=adoption_fee_amount,
                    adoption_fee_currency=adoption_fee_currency,
                    pawlytics_payload=pet_data,
                )
                db.add(new_pet)
                await db.flush()  # Flush to get the ID

                # Sync pet events if available
                events = pet_data.get("events", [])
                for event_data in events:
                    event_id = event_data.get("id")
                    if not event_id:
                        continue

                    # Check if event already exists
                    event_stmt = select(PetEvent).where(
                        PetEvent.pet_id == new_pet.id,
                        PetEvent.title == event_data.get("event_type", "Unknown")
                    ).where(
                        PetEvent.event_date == parse_date(event_data.get("date"))
                    )
                    event_result = await db.execute(event_stmt)
                    existing_event = event_result.scalar_one_or_none()

                    if not existing_event:
                        event_date = parse_date(event_data.get("date")) or datetime.now(timezone.utc)
                        pet_event = PetEvent(
                            pet_id=new_pet.id,
                            title=event_data.get("event_type", "Unknown"),
                            description=event_data.get("note"),
                            event_type=event_data.get("event_type", "other").lower(),
                            event_date=event_date,
                        )
                        db.add(pet_event)

            synced_count += 1

        await db.commit()

        # Update sync status
        sync_status.last_successful_sync = datetime.now(timezone.utc)
        sync_status.is_running = False
        sync_status.error_message = None
        await db.commit()

        logger.info(f"Successfully synced {synced_count} pets from Pawlytics")
        return {"success": True, "synced_count": synced_count, "error": None}

    except Exception as e:
        logger.error(f"Error syncing pets: {e}")

        # Update sync status with error
        sync_status.is_running = False
        sync_status.error_message = str(e)[:1000]
        await db.commit()

        return {"success": False, "synced_count": 0, "error": str(e)}
