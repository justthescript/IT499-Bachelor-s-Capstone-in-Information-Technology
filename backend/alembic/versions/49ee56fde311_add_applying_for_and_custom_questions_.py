"""add_applying_for_and_custom_questions_to_applications

Revision ID: 49ee56fde311
Revises: 31bf5950394d
Create Date: 2026-01-24 16:39:36.709963

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '49ee56fde311'
down_revision = '31bf5950394d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add applying_for column (pet name they're applying for)
    op.add_column('applications', sa.Column('applying_for', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_applications_applying_for'), 'applications', ['applying_for'], unique=False)

    # Add custom_questions column (JSON array of Q&A objects)
    op.add_column('applications', sa.Column('custom_questions', sa.JSON(), nullable=True))


def downgrade() -> None:
    # Remove columns
    op.drop_index(op.f('ix_applications_applying_for'), table_name='applications')
    op.drop_column('applications', 'custom_questions')
    op.drop_column('applications', 'applying_for')
