"""add_application_scorecard_fields

Revision ID: 6ac533e73b40
Revises: 27aa9371815a
Create Date: 2026-01-24 19:03:48.809140

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6ac533e73b40'
down_revision = '27aa9371815a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add scorecard boolean fields to applications table
    op.add_column('applications', sa.Column('scorecard_vet_check', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('applications', sa.Column('scorecard_reference_1', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('applications', sa.Column('scorecard_reference_2', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('applications', sa.Column('scorecard_virtual_home_visit', sa.Boolean(), nullable=False, server_default='false'))


def downgrade() -> None:
    # Remove scorecard fields
    op.drop_column('applications', 'scorecard_virtual_home_visit')
    op.drop_column('applications', 'scorecard_reference_2')
    op.drop_column('applications', 'scorecard_reference_1')
    op.drop_column('applications', 'scorecard_vet_check')
