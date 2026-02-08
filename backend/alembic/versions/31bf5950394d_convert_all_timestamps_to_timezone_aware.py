"""convert_all_timestamps_to_timezone_aware

Revision ID: 31bf5950394d
Revises: b7f581389445
Create Date: 2026-01-24 16:19:35.260155

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '31bf5950394d'
down_revision = 'b7f581389445'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Convert all timestamp columns to TIMESTAMP WITH TIME ZONE

    # applications table
    op.execute('ALTER TABLE applications ALTER COLUMN submitted_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE applications ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE applications ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')

    # application_statuses table
    op.execute('ALTER TABLE application_statuses ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE application_statuses ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')

    # assignments table
    op.execute('ALTER TABLE assignments ALTER COLUMN start_date TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE assignments ALTER COLUMN end_date TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE assignments ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE assignments ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')

    # audit_logs table
    op.execute('ALTER TABLE audit_logs ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')

    # communication_logs table
    op.execute('ALTER TABLE communication_logs ALTER COLUMN sent_at TYPE TIMESTAMP WITH TIME ZONE')

    # fosters table
    op.execute('ALTER TABLE fosters ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE fosters ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')

    # pets table
    op.execute('ALTER TABLE pets ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE pets ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')

    # pet_events table
    op.execute('ALTER TABLE pet_events ALTER COLUMN event_date TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE pet_events ALTER COLUMN reminder_date TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE pet_events ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE pet_events ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')

    # tasks table
    op.execute('ALTER TABLE tasks ALTER COLUMN due_date TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE tasks ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')

    # task_templates table
    op.execute('ALTER TABLE task_templates ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')

    # users table
    op.execute('ALTER TABLE users ALTER COLUMN created_at TYPE TIMESTAMP WITH TIME ZONE')
    op.execute('ALTER TABLE users ALTER COLUMN updated_at TYPE TIMESTAMP WITH TIME ZONE')


def downgrade() -> None:
    # Revert to TIMESTAMP WITHOUT TIME ZONE

    # applications table
    op.execute('ALTER TABLE applications ALTER COLUMN submitted_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE applications ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE applications ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # application_statuses table
    op.execute('ALTER TABLE application_statuses ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE application_statuses ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # assignments table
    op.execute('ALTER TABLE assignments ALTER COLUMN start_date TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE assignments ALTER COLUMN end_date TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE assignments ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE assignments ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # audit_logs table
    op.execute('ALTER TABLE audit_logs ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # communication_logs table
    op.execute('ALTER TABLE communication_logs ALTER COLUMN sent_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # fosters table
    op.execute('ALTER TABLE fosters ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE fosters ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # pets table
    op.execute('ALTER TABLE pets ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE pets ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # pet_events table
    op.execute('ALTER TABLE pet_events ALTER COLUMN event_date TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE pet_events ALTER COLUMN reminder_date TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE pet_events ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE pet_events ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # tasks table
    op.execute('ALTER TABLE tasks ALTER COLUMN due_date TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE tasks ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # task_templates table
    op.execute('ALTER TABLE task_templates ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')

    # users table
    op.execute('ALTER TABLE users ALTER COLUMN created_at TYPE TIMESTAMP WITHOUT TIME ZONE')
    op.execute('ALTER TABLE users ALTER COLUMN updated_at TYPE TIMESTAMP WITHOUT TIME ZONE')
