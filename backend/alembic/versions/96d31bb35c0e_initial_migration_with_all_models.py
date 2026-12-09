"""Initial migration with all models - safe version for existing data

Revision ID: 96d31bb35c0e
Revises: 
Create Date: 2026-12-06 20:06:00.570192

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite


# revision identifiers, used by Alembic.
revision: str = '96d31bb35c0e'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ### Create new tables first ###
    
    # Departments table
    op.create_table(
        'departments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    
    # Teams table
    op.create_table(
        'teams',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('department_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    
    # SLA Policies table
    op.create_table(
        'sla_policies',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('priority', sa.Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='slapriority'), nullable=False),
        sa.Column('response_time_minutes', sa.Integer(), nullable=False),
        sa.Column('resolution_time_minutes', sa.Integer(), nullable=False),
        sa.Column('business_hours_only', sa.Boolean(), nullable=False, default=True),
        sa.Column('business_hours_start', sa.Integer(), nullable=False, default=9),
        sa.Column('business_hours_end', sa.Integer(), nullable=False, default=17),
        sa.Column('business_days', sa.String(length=20), nullable=False, default='1,2,3,4,5'),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('priority')
    )
    op.create_index(op.f('ix_sla_policies_priority'), 'sla_policies', ['priority'], unique=False)
    
    # Knowledge Categories table
    op.create_table(
        'knowledge_categories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=False, default=0),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    
    # SLA Trackers table
    op.create_table(
        'sla_trackers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ticket_id', sa.Integer(), nullable=False),
        sa.Column('policy_id', sa.Integer(), nullable=True),
        sa.Column('response_due_at', sa.DateTime(), nullable=True),
        sa.Column('resolution_due_at', sa.DateTime(), nullable=True),
        sa.Column('first_response_at', sa.DateTime(), nullable=True),
        sa.Column('is_response_breached', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_resolution_breached', sa.Boolean(), nullable=False, default=False),
        sa.Column('response_breached_at', sa.DateTime(), nullable=True),
        sa.Column('resolution_breached_at', sa.DateTime(), nullable=True),
        sa.Column('escalation_level', sa.Integer(), nullable=False, default=0),
        sa.Column('last_escalated_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['policy_id'], ['sla_policies.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('ticket_id')
    )
    op.create_index(op.f('ix_sla_trackers_policy_id'), 'sla_trackers', ['policy_id'], unique=False)
    op.create_index(op.f('ix_sla_trackers_ticket_id'), 'sla_trackers', ['ticket_id'], unique=False)
    
    # Comments table
    op.create_table(
        'comments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ticket_id', sa.Integer(), nullable=False),
        sa.Column('author_id', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('visibility', sa.Enum('PUBLIC', 'INTERNAL', name='commentvisibility'), nullable=False, default='PUBLIC'),
        sa.Column('is_system', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['author_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_comments_ticket_id'), 'comments', ['ticket_id'], unique=False)
    
    # Attachments table
    op.create_table(
        'attachments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ticket_id', sa.Integer(), nullable=False),
        sa.Column('comment_id', sa.Integer(), nullable=True),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('stored_filename', sa.String(length=255), nullable=False),
        sa.Column('content_type', sa.String(length=100), nullable=True),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('uploaded_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['comment_id'], ['comments.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_attachments_comment_id'), 'attachments', ['comment_id'], unique=False)
    op.create_index(op.f('ix_attachments_ticket_id'), 'attachments', ['ticket_id'], unique=False)
    
    # Notifications table
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('type', sa.Enum('TICKET_CREATED', 'TICKET_ASSIGNED', 'TICKET_REASSIGNED', 'STATUS_CHANGED', 'COMMENT_ADDED', 'INFO_REQUESTED', 'SLA_WARNING', 'SLA_BREACHED', 'TICKET_RESOLVED', 'TICKET_CLOSED', 'TICKET_REOPENED', 'MENTION', name='notificationtype'), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('ticket_id', sa.Integer(), nullable=True),
        sa.Column('comment_id', sa.Integer(), nullable=True),
        sa.Column('actor_id', sa.Integer(), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, default=False),
        sa.Column('read_at', sa.DateTime(), nullable=True),
        sa.Column('channels', sa.Enum('IN_APP', 'EMAIL', 'BOTH', name='notificationchannel'), nullable=False, default='IN_APP'),
        sa.Column('email_sent', sa.Boolean(), nullable=False, default=False),
        sa.Column('email_sent_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['comment_id'], ['comments.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_notifications_user_unread', 'notifications', ['user_id', 'is_read'], unique=False)
    op.create_index('ix_notifications_user_created', 'notifications', ['user_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_notifications_ticket_id'), 'notifications', ['ticket_id'], unique=False)
    op.create_index(op.f('ix_notifications_type'), 'notifications', ['type'], unique=False)
    
    # Audit Logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('action', sa.Enum('CREATE', 'READ', 'UPDATE', 'DELETE', 'LOGIN', 'LOGOUT', 'LOGIN_FAILED', 'PASSWORD_CHANGE', 'ROLE_CHANGE', 'USER_ACTIVATE', 'USER_DEACTIVATE', 'TICKET_ASSIGN', 'TICKET_REASSIGN', 'TICKET_STATUS_CHANGE', 'SLA_CONFIG_CHANGE', 'BACKUP_CREATE', 'BACKUP_RESTORE', 'SETTINGS_CHANGE', 'EXPORT_DATA', name='auditaction'), nullable=False),
        sa.Column('resource_type', sa.String(length=50), nullable=True),
        sa.Column('resource_id', sa.Integer(), nullable=True),
        sa.Column('old_values', sa.Text(), nullable=True),
        sa.Column('new_values', sa.Text(), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('success', sa.Boolean(), nullable=False, default=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_audit_logs_user_action', 'audit_logs', ['user_id', 'action'], unique=False)
    op.create_index('ix_audit_logs_resource', 'audit_logs', ['resource_type', 'resource_id'], unique=False)
    op.create_index('ix_audit_logs_created', 'audit_logs', ['created_at'], unique=False)
    op.create_index(op.f('ix_audit_logs_user_id'), 'audit_logs', ['user_id'], unique=False)
    
    # Knowledge Feedback table
    op.create_table(
        'knowledge_feedback',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('article_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('is_helpful', sa.Boolean(), nullable=False),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['article_id'], ['knowledge_documents.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_knowledge_feedback_article_id'), 'knowledge_feedback', ['article_id'], unique=False)
    op.create_index(op.f('ix_knowledge_feedback_user_id'), 'knowledge_feedback', ['user_id'], unique=False)
    
    # Knowledge Ticket Links table
    op.create_table(
        'knowledge_ticket_links',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('article_id', sa.Integer(), nullable=False),
        sa.Column('ticket_id', sa.Integer(), nullable=False),
        sa.Column('linked_by', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.ForeignKeyConstraint(['article_id'], ['knowledge_documents.id'], ),
        sa.ForeignKeyConstraint(['linked_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_knowledge_ticket_links_article_id'), 'knowledge_ticket_links', ['article_id'], unique=False)
    op.create_index(op.f('ix_knowledge_ticket_links_ticket_id'), 'knowledge_ticket_links', ['ticket_id'], unique=False)
    
    # ### Add columns to existing tables (nullable first) ###
    
    # Users table - add nullable columns
    op.add_column('users', sa.Column('department_id', sa.Integer(), nullable=True))
    op.add_column('users', sa.Column('team_id', sa.Integer(), nullable=True))
    op.add_column('users', sa.Column('is_active', sa.Boolean(), nullable=True))
    op.add_column('users', sa.Column('last_login', sa.DateTime(), nullable=True))
    op.add_column('users', sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True))
    op.create_index(op.f('ix_users_department_id'), 'users', ['department_id'], unique=False)
    op.create_index(op.f('ix_users_role'), 'users', ['role'], unique=False)
    op.create_index(op.f('ix_users_team_id'), 'users', ['team_id'], unique=False)
    op.create_foreign_key(None, 'users', 'teams', ['team_id'], ['id'])
    op.create_foreign_key(None, 'users', 'departments', ['department_id'], ['id'])
    
    # Update existing users to have is_active = True
    op.execute("UPDATE users SET is_active = 1 WHERE is_active IS NULL")
    
    # Make is_active non-nullable
    op.alter_column('users', 'is_active', nullable=False)
    
    # Tickets table - add nullable columns
    op.add_column('tickets', sa.Column('ticket_number', sa.String(length=30), nullable=True))
    op.add_column('tickets', sa.Column('impact', sa.Enum('LOW', 'MEDIUM', 'HIGH', name='ticketimpact'), nullable=True))
    op.add_column('tickets', sa.Column('urgency', sa.Enum('LOW', 'MEDIUM', 'HIGH', name='ticketurgency'), nullable=True))
    op.add_column('tickets', sa.Column('department_id', sa.Integer(), nullable=True))
    op.add_column('tickets', sa.Column('team_id', sa.Integer(), nullable=True))
    op.add_column('tickets', sa.Column('tags', sa.Text(), nullable=True))
    op.add_column('tickets', sa.Column('due_date', sa.DateTime(), nullable=True))
    op.add_column('tickets', sa.Column('sla_deadline', sa.DateTime(), nullable=True))
    op.add_column('tickets', sa.Column('resolution_date', sa.DateTime(), nullable=True))
    op.add_column('tickets', sa.Column('resolution_notes', sa.Text(), nullable=True))
    op.create_index(op.f('ix_tickets_category'), 'tickets', ['category'], unique=False)
    op.create_index(op.f('ix_tickets_created_by'), 'tickets', ['created_by'], unique=False)
    op.create_index(op.f('ix_tickets_department_id'), 'tickets', ['department_id'], unique=False)
    op.create_index(op.f('ix_tickets_priority'), 'tickets', ['priority'], unique=False)
    op.create_index(op.f('ix_tickets_status'), 'tickets', ['status'], unique=False)
    op.create_index(op.f('ix_tickets_team_id'), 'tickets', ['team_id'], unique=False)
    op.create_index(op.f('ix_tickets_ticket_number'), 'tickets', ['ticket_number'], unique=True)
    op.create_foreign_key(None, 'tickets', 'teams', ['team_id'], ['id'])
    op.create_foreign_key(None, 'tickets', 'departments', ['department_id'], ['id'])
    
    # Generate ticket numbers for existing tickets
    # SQLite doesn't support ROW_NUMBER(), use a correlated subquery
    op.execute("""
        UPDATE tickets 
        SET ticket_number = 'RIT-' || strftime('%Y', created_at) || '-' || printf('%05d', id)
        WHERE ticket_number IS NULL
    """)
    
    # Knowledge Documents table - add nullable columns
    op.add_column('knowledge_documents', sa.Column('summary', sa.Text(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('category_id', sa.Integer(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('tags', sa.Text(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('status', sa.Enum('DRAFT', 'PUBLISHED', 'ARCHIVED', name='articlestatus'), nullable=True))
    op.add_column('knowledge_documents', sa.Column('view_count', sa.Integer(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('helpful_count', sa.Integer(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('not_helpful_count', sa.Integer(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('created_by', sa.Integer(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('updated_by', sa.Integer(), nullable=True))
    op.add_column('knowledge_documents', sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True))
    op.add_column('knowledge_documents', sa.Column('published_at', sa.DateTime(), nullable=True))
    op.create_index(op.f('ix_knowledge_documents_category_id'), 'knowledge_documents', ['category_id'], unique=False)
    op.create_index('ix_knowledge_documents_category_status', 'knowledge_documents', ['category_id', 'status'], unique=False)
    op.create_index(op.f('ix_knowledge_documents_status'), 'knowledge_documents', ['status'], unique=False)
    op.create_index('ix_knowledge_documents_status_created', 'knowledge_documents', ['status', 'created_at'], unique=False)
    op.create_index(op.f('ix_knowledge_documents_title'), 'knowledge_documents', ['title'], unique=False)
    op.create_foreign_key(None, 'knowledge_documents', 'users', ['updated_by'], ['id'])
    op.create_foreign_key(None, 'knowledge_documents', 'users', ['created_by'], ['id'])
    op.create_foreign_key(None, 'knowledge_documents', 'knowledge_categories', ['category_id'], ['id'])
    
    # Update existing knowledge documents with defaults
    op.execute("UPDATE knowledge_documents SET status = 'PUBLISHED' WHERE status IS NULL")
    op.execute("UPDATE knowledge_documents SET view_count = 0 WHERE view_count IS NULL")
    op.execute("UPDATE knowledge_documents SET helpful_count = 0 WHERE helpful_count IS NULL")
    op.execute("UPDATE knowledge_documents SET not_helpful_count = 0 WHERE not_helpful_count IS NULL")
    op.execute("UPDATE knowledge_documents SET created_by = 1 WHERE created_by IS NULL")
    
    # Make some columns non-nullable
    op.alter_column('knowledge_documents', 'status', nullable=False)
    op.alter_column('knowledge_documents', 'view_count', nullable=False)
    op.alter_column('knowledge_documents', 'helpful_count', nullable=False)
    op.alter_column('knowledge_documents', 'not_helpful_count', nullable=False)
    op.alter_column('knowledge_documents', 'created_by', nullable=False)
    
    # Ticket Assignments table
    op.add_column('ticket_assignments', sa.Column('reassigned_from_id', sa.Integer(), nullable=True))
    op.add_column('ticket_assignments', sa.Column('note', sa.Text(), nullable=True))
    op.create_index(op.f('ix_ticket_assignments_is_current'), 'ticket_assignments', ['is_current'], unique=False)
    op.create_index(op.f('ix_ticket_assignments_support_user_id'), 'ticket_assignments', ['support_user_id'], unique=False)
    op.create_index(op.f('ix_ticket_assignments_ticket_id'), 'ticket_assignments', ['ticket_id'], unique=False)
    op.create_foreign_key(None, 'ticket_assignments', 'users', ['reassigned_from_id'], ['id'])
    
    # Ticket History table
    op.add_column('ticket_history', sa.Column('field_name', sa.String(length=50), nullable=True))
    op.create_index(op.f('ix_ticket_history_created_at'), 'ticket_history', ['created_at'], unique=False)
    op.create_index('ix_ticket_history_ticket_created', 'ticket_history', ['ticket_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_ticket_history_ticket_id'), 'ticket_history', ['ticket_id'], unique=False)
    
    # Insert default SLA policies
    op.execute("""
        INSERT INTO sla_policies (name, priority, response_time_minutes, resolution_time_minutes, business_hours_only, business_hours_start, business_hours_end, business_days, is_active, created_at, updated_at)
        VALUES 
        ('Critical SLA', 'CRITICAL', 15, 240, 1, 9, 17, '1,2,3,4,5', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('High SLA', 'HIGH', 60, 480, 1, 9, 17, '1,2,3,4,5', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Medium SLA', 'MEDIUM', 240, 1440, 1, 9, 17, '1,2,3,4,5', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Low SLA', 'LOW', 480, 4320, 1, 9, 17, '1,2,3,4,5', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    """)
    
    # Insert default knowledge categories
    op.execute("""
        INSERT INTO knowledge_categories (name, description, display_order, created_at, updated_at)
        VALUES 
        ('Network', 'Network connectivity and infrastructure issues', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Hardware', 'Computer hardware and peripherals', 2, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Software', 'Application and software issues', 3, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Security', 'Security incidents and vulnerabilities', 4, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Access', 'Account access and authentication', 5, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Email', 'Email and messaging', 6, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('Printer', 'Printer and scanner issues', 7, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
        ('General', 'General IT support', 8, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    """)
    
    # Insert default department
    op.execute("""
        INSERT INTO departments (name, description, created_at, updated_at)
        VALUES ('IT Department', 'Information Technology Department', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    """)
    
    # Insert default team
    op.execute("""
        INSERT INTO teams (name, description, department_id, created_at, updated_at)
        VALUES ('IT Support Team', 'Primary IT Support Team', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    """)


def downgrade() -> None:
    # ### Drop new tables first ###
    op.drop_table('knowledge_ticket_links')
    op.drop_table('knowledge_feedback')
    op.drop_table('audit_logs')
    op.drop_table('notifications')
    op.drop_table('attachments')
    op.drop_table('comments')
    op.drop_table('sla_trackers')
    op.drop_table('knowledge_categories')
    op.drop_table('sla_policies')
    op.drop_table('teams')
    op.drop_table('departments')
    
    # ### Remove columns from existing tables ###
    op.drop_constraint(None, 'users', type_='foreignkey')
    op.drop_constraint(None, 'users', type_='foreignkey')
    op.drop_index(op.f('ix_users_team_id'), table_name='users')
    op.drop_index(op.f('ix_users_role'), table_name='users')
    op.drop_index(op.f('ix_users_department_id'), table_name='users')
    op.drop_column('users', 'updated_at')
    op.drop_column('users', 'last_login')
    op.drop_column('users', 'is_active')
    op.drop_column('users', 'team_id')
    op.drop_column('users', 'department_id')
    
    op.drop_constraint(None, 'tickets', type_='foreignkey')
    op.drop_constraint(None, 'tickets', type_='foreignkey')
    op.drop_index(op.f('ix_tickets_ticket_number'), table_name='tickets')
    op.drop_index(op.f('ix_tickets_team_id'), table_name='tickets')
    op.drop_index(op.f('ix_tickets_status'), table_name='tickets')
    op.drop_index(op.f('ix_tickets_priority'), table_name='tickets')
    op.drop_index(op.f('ix_tickets_department_id'), table_name='tickets')
    op.drop_index(op.f('ix_tickets_created_by'), table_name='tickets')
    op.drop_index(op.f('ix_tickets_category'), table_name='tickets')
    op.drop_column('tickets', 'resolution_notes')
    op.drop_column('tickets', 'resolution_date')
    op.drop_column('tickets', 'sla_deadline')
    op.drop_column('tickets', 'due_date')
    op.drop_column('tickets', 'tags')
    op.drop_column('tickets', 'team_id')
    op.drop_column('tickets', 'department_id')
    op.drop_column('tickets', 'urgency')
    op.drop_column('tickets', 'impact')
    op.drop_column('tickets', 'ticket_number')
    
    op.drop_constraint(None, 'knowledge_documents', type_='foreignkey')
    op.drop_constraint(None, 'knowledge_documents', type_='foreignkey')
    op.drop_constraint(None, 'knowledge_documents', type_='foreignkey')
    op.drop_index(op.f('ix_knowledge_documents_title'), table_name='knowledge_documents')
    op.drop_index('ix_knowledge_documents_status_created', table_name='knowledge_documents')
    op.drop_index(op.f('ix_knowledge_documents_status'), table_name='knowledge_documents')
    op.drop_index('ix_knowledge_documents_category_status', table_name='knowledge_documents')
    op.drop_index(op.f('ix_knowledge_documents_category_id'), table_name='knowledge_documents')
    op.drop_column('knowledge_documents', 'published_at')
    op.drop_column('knowledge_documents', 'updated_at')
    op.drop_column('knowledge_documents', 'updated_by')
    op.drop_column('knowledge_documents', 'created_by')
    op.drop_column('knowledge_documents', 'not_helpful_count')
    op.drop_column('knowledge_documents', 'helpful_count')
    op.drop_column('knowledge_documents', 'view_count')
    op.drop_column('knowledge_documents', 'status')
    op.drop_column('knowledge_documents', 'tags')
    op.drop_column('knowledge_documents', 'category_id')
    op.drop_column('knowledge_documents', 'summary')
    
    op.drop_constraint(None, 'ticket_assignments', type_='foreignkey')
    op.drop_index(op.f('ix_ticket_assignments_ticket_id'), table_name='ticket_assignments')
    op.drop_index(op.f('ix_ticket_assignments_support_user_id'), table_name='ticket_assignments')
    op.drop_index(op.f('ix_ticket_assignments_is_current'), table_name='ticket_assignments')
    op.drop_column('ticket_assignments', 'note')
    op.drop_column('ticket_assignments', 'reassigned_from_id')
    
    op.drop_index(op.f('ix_ticket_history_ticket_id'), table_name='ticket_history')
    op.drop_index('ix_ticket_history_ticket_created', table_name='ticket_history')
    op.drop_index(op.f('ix_ticket_history_created_at'), table_name='ticket_history')
    op.drop_column('ticket_history', 'field_name')