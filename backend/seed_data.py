"""
Seed data script for development environment.
Creates a default admin user and sample data.
"""
import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.user import User, UserRole
from app.models.application_status import ApplicationStatus
from app.core.security import get_password_hash
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def seed_data():
    """Seed development database with initial data."""
    async with AsyncSessionLocal() as db:
        try:
            # Check if admin user exists
            stmt = select(User).where(User.email == "admin@rescueops.org")
            result = await db.execute(stmt)
            admin = result.scalar_one_or_none()

            if not admin:
                # Create admin user
                admin = User(
                    email="admin@rescueops.org",
                    hashed_password=get_password_hash("admin123"),
                    full_name="Admin User",
                    role=UserRole.ADMIN,
                    is_active=True,
                )
                db.add(admin)
                logger.info("Created admin user: admin@rescueops.org / admin123")

            # Create coordinator user
            stmt = select(User).where(User.email == "coordinator@rescueops.org")
            result = await db.execute(stmt)
            coordinator = result.scalar_one_or_none()

            if not coordinator:
                coordinator = User(
                    email="coordinator@rescueops.org",
                    hashed_password=get_password_hash("coord123"),
                    full_name="Coordinator User",
                    role=UserRole.COORDINATOR,
                    is_active=True,
                )
                db.add(coordinator)
                logger.info("Created coordinator user: coordinator@rescueops.org / coord123")

            # Create volunteer user
            stmt = select(User).where(User.email == "volunteer@rescueops.org")
            result = await db.execute(stmt)
            volunteer = result.scalar_one_or_none()

            if not volunteer:
                volunteer = User(
                    email="volunteer@rescueops.org",
                    hashed_password=get_password_hash("volunteer123"),
                    full_name="Volunteer User",
                    role=UserRole.VOLUNTEER,
                    is_active=True,
                )
                db.add(volunteer)
                logger.info("Created volunteer user: volunteer@rescueops.org / volunteer123")

            await db.commit()
            logger.info("Seed data created successfully!")

        except Exception as e:
            logger.error(f"Error seeding data: {e}")
            await db.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(seed_data())
