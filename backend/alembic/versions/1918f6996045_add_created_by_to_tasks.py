"""add_created_by_to_tasks

Revision ID: 1918f6996045
Revises: 6ac533e73b40
Create Date: 2026-01-24 23:34:10.131080

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1918f6996045'
down_revision = '6ac533e73b40'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add created_by_user_id field to tasks table
    op.add_column('tasks', sa.Column('created_by_user_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_tasks_created_by_user_id', 'tasks', 'users', ['created_by_user_id'], ['id'])
    op.create_index(op.f('ix_tasks_created_by_user_id'), 'tasks', ['created_by_user_id'], unique=False)


def downgrade() -> None:
    # Remove created_by_user_id field
    op.drop_index(op.f('ix_tasks_created_by_user_id'), table_name='tasks')
    op.drop_constraint('fk_tasks_created_by_user_id', 'tasks', type_='foreignkey')
    op.drop_column('tasks', 'created_by_user_id')
