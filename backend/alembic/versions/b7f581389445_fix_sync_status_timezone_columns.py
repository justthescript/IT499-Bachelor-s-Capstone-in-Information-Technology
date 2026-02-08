"""fix_sync_status_timezone_columns

Revision ID: b7f581389445
Revises: ba6a6f629808
Create Date: 2026-01-24 16:17:23.436791

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b7f581389445'
down_revision = 'ba6a6f629808'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Convert sync_status timestamp columns to TIMESTAMP WITH TIME ZONE
    op.execute('ALTER TABLE sync_status ALTER COLUMN last_successful_sync TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE sync_status ALTER COLUMN last_sync_attempt TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE sync_status ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')


def downgrade() -> None:
    # Revert to TIMESTAMP WITHOUT TIME ZONE
    op.execute('ALTER TABLE sync_status ALTER COLUMN last_successful_sync TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE sync_status ALTER COLUMN last_sync_attempt TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE sync_status ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')
