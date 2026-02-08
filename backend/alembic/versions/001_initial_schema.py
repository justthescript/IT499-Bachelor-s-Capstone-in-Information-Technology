"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-01-21 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_id', 'users', ['id'])
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    # Create application_statuses table
    op.create_table(
        'application_statuses',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_closed', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('color', sa.String(length=50), nullable=False, server_default='gray'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_application_statuses_id', 'application_statuses', ['id'])
    op.create_index('ix_application_statuses_name', 'application_statuses', ['name'], unique=True)

    # Create applications table
    op.create_table(
        'applications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('pawlytics_id', sa.String(length=255), nullable=False),
        sa.Column('applicant_name', sa.String(length=255), nullable=False),
        sa.Column('applicant_email', sa.String(length=255), nullable=False),
        sa.Column('applicant_phone', sa.String(length=50), nullable=True),
        sa.Column('application_type', sa.String(length=100), nullable=False),
        sa.Column('submitted_at', sa.DateTime(), nullable=False),
        sa.Column('pawlytics_payload', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('custom_status_id', sa.Integer(), nullable=True),
        sa.Column('assigned_user_id', sa.Integer(), nullable=True),
        sa.Column('internal_summary', sa.Text(), nullable=True),
        sa.Column('internal_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['custom_status_id'], ['application_statuses.id']),
        sa.ForeignKeyConstraint(['assigned_user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_applications_id', 'applications', ['id'])
    op.create_index('ix_applications_pawlytics_id', 'applications', ['pawlytics_id'], unique=True)
    op.create_index('ix_applications_applicant_email', 'applications', ['applicant_email'])
    op.create_index('ix_applications_application_type', 'applications', ['application_type'])
    op.create_index('ix_applications_submitted_at', 'applications', ['submitted_at'])
    op.create_index('ix_applications_custom_status_id', 'applications', ['custom_status_id'])
    op.create_index('ix_applications_assigned_user_id', 'applications', ['assigned_user_id'])

    # Create tasks table
    op.create_table(
        'tasks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('owner_user_id', sa.Integer(), nullable=True),
        sa.Column('due_date', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='Not Started'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id']),
        sa.ForeignKeyConstraint(['owner_user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_tasks_id', 'tasks', ['id'])
    op.create_index('ix_tasks_application_id', 'tasks', ['application_id'])
    op.create_index('ix_tasks_owner_user_id', 'tasks', ['owner_user_id'])
    op.create_index('ix_tasks_due_date', 'tasks', ['due_date'])

    # Create task_templates table
    op.create_table(
        'task_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('trigger_status_id', sa.Integer(), nullable=False),
        sa.Column('task_title', sa.String(length=255), nullable=False),
        sa.Column('task_description', sa.Text(), nullable=True),
        sa.Column('days_until_due', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['trigger_status_id'], ['application_statuses.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_task_templates_id', 'task_templates', ['id'])
    op.create_index('ix_task_templates_trigger_status_id', 'task_templates', ['trigger_status_id'])

    # Create fosters table
    op.create_table(
        'fosters',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('application_id', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('phone', sa.String(length=50), nullable=True),
        sa.Column('foster_status', sa.String(length=50), nullable=False, server_default='Active'),
        sa.Column('capacity_max', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('preferences', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('important_notes', sa.Text(), nullable=True),
        sa.Column('last_profile_update', sa.DateTime(), nullable=True),
        sa.Column('availability', sa.String(length=50), nullable=False, server_default='Unavailable'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['application_id'], ['applications.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_fosters_id', 'fosters', ['id'])
    op.create_index('ix_fosters_application_id', 'fosters', ['application_id'], unique=True)
    op.create_index('ix_fosters_name', 'fosters', ['name'])
    op.create_index('ix_fosters_email', 'fosters', ['email'])
    op.create_index('ix_fosters_availability', 'fosters', ['availability'])

    # Create assignments table
    op.create_table(
        'assignments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('foster_id', sa.Integer(), nullable=False),
        sa.Column('pet_id', sa.String(length=255), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='Active'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['foster_id'], ['fosters.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_assignments_id', 'assignments', ['id'])
    op.create_index('ix_assignments_foster_id', 'assignments', ['foster_id'])
    op.create_index('ix_assignments_pet_id', 'assignments', ['pet_id'])
    op.create_index('ix_assignments_status', 'assignments', ['status'])

    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('entity_type', sa.String(length=100), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('before_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('after_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_audit_logs_id', 'audit_logs', ['id'])
    op.create_index('ix_audit_logs_user_id', 'audit_logs', ['user_id'])
    op.create_index('ix_audit_logs_entity_type', 'audit_logs', ['entity_type'])
    op.create_index('ix_audit_logs_entity_id', 'audit_logs', ['entity_id'])
    op.create_index('ix_audit_logs_created_at', 'audit_logs', ['created_at'])

    # Create communication_logs table
    op.create_table(
        'communication_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('recipient', sa.String(length=255), nullable=False),
        sa.Column('channel', sa.String(length=50), nullable=False),
        sa.Column('template_key', sa.String(length=100), nullable=False),
        sa.Column('subject', sa.String(length=500), nullable=True),
        sa.Column('body_preview', sa.Text(), nullable=True),
        sa.Column('sent_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='sent'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_communication_logs_id', 'communication_logs', ['id'])
    op.create_index('ix_communication_logs_recipient', 'communication_logs', ['recipient'])
    op.create_index('ix_communication_logs_template_key', 'communication_logs', ['template_key'])
    op.create_index('ix_communication_logs_sent_at', 'communication_logs', ['sent_at'])

    # Create sync_status table
    op.create_table(
        'sync_status',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('sync_key', sa.String(length=100), nullable=False),
        sa.Column('last_successful_sync', sa.DateTime(), nullable=True),
        sa.Column('last_sync_attempt', sa.DateTime(), nullable=True),
        sa.Column('is_running', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('error_message', sa.String(length=1000), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sync_status_id', 'sync_status', ['id'])
    op.create_index('ix_sync_status_sync_key', 'sync_status', ['sync_key'], unique=True)

    # Insert default application statuses
    op.execute("""
        INSERT INTO application_statuses (name, "order", is_closed, color) VALUES
        ('New', 1, false, 'blue'),
        ('Under Review', 2, false, 'yellow'),
        ('Approved', 3, false, 'green'),
        ('Rejected', 4, true, 'red'),
        ('Pending Information', 5, false, 'orange')
    """)

    # Insert Pawlytics sync status record
    op.execute("""
        INSERT INTO sync_status (sync_key, is_running) VALUES ('pawlytics_applications', false)
    """)


def downgrade() -> None:
    op.drop_table('sync_status')
    op.drop_table('communication_logs')
    op.drop_table('audit_logs')
    op.drop_table('assignments')
    op.drop_table('fosters')
    op.drop_table('task_templates')
    op.drop_table('tasks')
    op.drop_table('applications')
    op.drop_table('application_statuses')
    op.drop_table('users')
