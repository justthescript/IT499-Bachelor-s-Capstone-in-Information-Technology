"""add_second_choice_to_applications

Revision ID: 27aa9371815a
Revises: 49ee56fde311
Create Date: 2026-01-24 16:51:23.338334

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '27aa9371815a'
down_revision = '49ee56fde311'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add second_choice column (extracted from question 3 answer)
    op.add_column('applications', sa.Column('second_choice', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_applications_second_choice'), 'applications', ['second_choice'], unique=False)


def downgrade() -> None:
    # Remove column
    op.drop_index(op.f('ix_applications_second_choice'), table_name='applications')
    op.drop_column('applications', 'second_choice')
