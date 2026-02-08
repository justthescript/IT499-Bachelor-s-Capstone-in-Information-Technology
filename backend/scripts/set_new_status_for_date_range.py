#!/usr/bin/env python3
"""
One-time script to set all applications submitted between 1/1/2026 and 1/24/2026
to a "New" status.

Usage:
    python scripts/set_new_status_for_date_range.py [--dry-run]

Options:
    --dry-run    Show what would be updated without making changes
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# Add the backend directory to the path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.models.application import Application
from app.models.application_status import ApplicationStatus


async def set_new_status_for_date_range(dry_run: bool = False):
    """Set all applications in date range to 'New' status."""

    # Date range: January 1, 2026 to January 24, 2026 (inclusive)
    start_date = datetime(2026, 1, 1, 0, 0, 0)
    end_date = datetime(2026, 1, 24, 23, 59, 59)

    # Create async engine and session
    engine = create_async_engine(settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"))
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        # First, find or create the "New" status
        stmt = select(ApplicationStatus).where(ApplicationStatus.name == "New")
        result = await db.execute(stmt)
        new_status = result.scalar_one_or_none()

        if not new_status:
            print("Creating 'New' status...")
            if not dry_run:
                new_status = ApplicationStatus(
                    name="New",
                    order=1,
                    is_closed=False,
                    color="blue"
                )
                db.add(new_status)
                await db.commit()
                await db.refresh(new_status)
                print(f"Created 'New' status with ID: {new_status.id}")
            else:
                print("[DRY RUN] Would create 'New' status")
                new_status_id = None
        else:
            print(f"Found existing 'New' status with ID: {new_status.id}")

        new_status_id = new_status.id if new_status else None

        # Find applications in the date range
        stmt = select(Application).where(
            and_(
                Application.submitted_at >= start_date,
                Application.submitted_at <= end_date,
            )
        )
        result = await db.execute(stmt)
        applications = result.scalars().all()

        print(f"\nFound {len(applications)} applications submitted between {start_date.date()} and {end_date.date()}")

        if not applications:
            print("No applications to update.")
            return

        # Show what will be updated
        updated_count = 0
        skipped_count = 0

        for app in applications:
            current_status = "None" if app.custom_status_id is None else f"ID:{app.custom_status_id}"

            if app.custom_status_id == new_status_id:
                print(f"  [SKIP] {app.applicant_name} ({app.submitted_at.date()}) - already has 'New' status")
                skipped_count += 1
            else:
                print(f"  [UPDATE] {app.applicant_name} ({app.submitted_at.date()}) - {current_status} -> New")
                if not dry_run and new_status_id:
                    app.custom_status_id = new_status_id
                updated_count += 1

        if not dry_run and updated_count > 0:
            await db.commit()
            print(f"\nSuccessfully updated {updated_count} applications to 'New' status")
            print(f"Skipped {skipped_count} applications (already had 'New' status)")
        else:
            print(f"\n[DRY RUN] Would update {updated_count} applications to 'New' status")
            print(f"[DRY RUN] Would skip {skipped_count} applications (already have 'New' status)")

    await engine.dispose()


def main():
    dry_run = "--dry-run" in sys.argv

    if dry_run:
        print("=" * 60)
        print("DRY RUN MODE - No changes will be made")
        print("=" * 60)
    else:
        print("=" * 60)
        print("LIVE MODE - Changes will be committed to database")
        print("=" * 60)
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != "yes":
            print("Aborted.")
            return

    print()
    asyncio.run(set_new_status_for_date_range(dry_run=dry_run))


if __name__ == "__main__":
    main()
