"""Add remaining missing columns

Revision ID: 4ca53da19116
Revises: 96d31bb35c0e
Create Date: 2026-12-06 20:10:35.858487

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4ca53da19116'
down_revision: Union[str, None] = '96d31bb35c0e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Knowledge Documents table - add missing columns
    with op.batch_alter_table('knowledge_documents') as batch_op:
        batch_op.add_column(sa.Column('summary', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('category_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('tags', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('status', sa.Enum('DRAFT', 'PUBLISHED', 'ARCHIVED', name='articlestatus'), nullable=True))
        batch_op.add_column(sa.Column('view_count', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('helpful_count', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('not_helpful_count', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('created_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('updated_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('published_at', sa.DateTime(), nullable=True))
        batch_op.create_index(op.f('ix_knowledge_documents_category_id'), ['category_id'], unique=False)
        batch_op.create_index('ix_knowledge_documents_category_status', ['category_id', 'status'], unique=False)
        batch_op.create_index(op.f('ix_knowledge_documents_status'), ['status'], unique=False)
        batch_op.create_index('ix_knowledge_documents_status_created', ['status', 'created_at'], unique=False)
        batch_op.create_index(op.f('ix_knowledge_documents_title'), ['title'], unique=False)
        batch_op.create_foreign_key('fk_knowledge_documents_updated_by', 'users', ['updated_by'], ['id'])
        batch_op.create_foreign_key('fk_knowledge_documents_created_by', 'users', ['created_by'], ['id'])
        batch_op.create_foreign_key('fk_knowledge_documents_category_id', 'knowledge_categories', ['category_id'], ['id'])
    
    # Update existing knowledge documents with defaults
    op.execute("UPDATE knowledge_documents SET status = 'PUBLISHED' WHERE status IS NULL")
    op.execute("UPDATE knowledge_documents SET view_count = 0 WHERE view_count IS NULL")
    op.execute("UPDATE knowledge_documents SET helpful_count = 0 WHERE helpful_count IS NULL")
    op.execute("UPDATE knowledge_documents SET not_helpful_count = 0 WHERE not_helpful_count IS NULL")
    op.execute("UPDATE knowledge_documents SET created_by = 1 WHERE created_by IS NULL")
    
    # Make some columns non-nullable
    with op.batch_alter_table('knowledge_documents') as batch_op:
        batch_op.alter_column('status', nullable=False)
        batch_op.alter_column('view_count', nullable=False)
        batch_op.alter_column('helpful_count', nullable=False)
        batch_op.alter_column('not_helpful_count', nullable=False)
        batch_op.alter_column('created_by', nullable=False)
    
    # Ticket Assignments table
    with op.batch_alter_table('ticket_assignments') as batch_op:
        batch_op.add_column(sa.Column('reassigned_from_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('note', sa.Text(), nullable=True))
        batch_op.create_index(op.f('ix_ticket_assignments_is_current'), ['is_current'], unique=False)
        batch_op.create_index(op.f('ix_ticket_assignments_support_user_id'), ['support_user_id'], unique=False)
        batch_op.create_index(op.f('ix_ticket_assignments_ticket_id'), ['ticket_id'], unique=False)
        batch_op.create_foreign_key('fk_ticket_assignments_reassigned_from', 'users', ['reassigned_from_id'], ['id'])
    
    # Ticket History table
    with op.batch_alter_table('ticket_history') as batch_op:
        batch_op.add_column(sa.Column('field_name', sa.String(length=50), nullable=True))
        batch_op.create_index(op.f('ix_ticket_history_created_at'), ['created_at'], unique=False)
        batch_op.create_index('ix_ticket_history_ticket_created', ['ticket_id', 'created_at'], unique=False)
        batch_op.create_index(op.f('ix_ticket_history_ticket_id'), ['ticket_id'], unique=False)


def downgrade() -> None:
    # Reverse order
    with op.batch_alter_table('ticket_history') as batch_op:
        batch_op.drop_index(op.f('ix_ticket_history_ticket_id'))
        batch_op.drop_index('ix_ticket_history_ticket_created')
        batch_op.drop_index(op.f('ix_ticket_history_created_at'))
        batch_op.drop_column('field_name')
    
    with op.batch_alter_table('ticket_assignments') as batch_op:
        batch_op.drop_constraint('fk_ticket_assignments_reassigned_from', type_='foreignkey')
        batch_op.drop_index(op.f('ix_ticket_assignments_ticket_id'))
        batch_op.drop_index(op.f('ix_ticket_assignments_support_user_id'))
        batch_op.drop_index(op.f('ix_ticket_assignments_is_current'))
        batch_op.drop_column('note')
        batch_op.drop_column('reassigned_from_id')
    
    with op.batch_alter_table('knowledge_documents') as batch_op:
        batch_op.drop_constraint('fk_knowledge_documents_updated_by', type_='foreignkey')
        batch_op.drop_constraint('fk_knowledge_documents_created_by', type_='foreignkey')
        batch_op.drop_constraint('fk_knowledge_documents_category_id', type_='foreignkey')
        batch_op.drop_index(op.f('ix_knowledge_documents_title'))
        batch_op.drop_index('ix_knowledge_documents_status_created')
        batch_op.drop_index(op.f('ix_knowledge_documents_status'))
        batch_op.drop_index('ix_knowledge_documents_category_status')
        batch_op.drop_index(op.f('ix_knowledge_documents_category_id'))
        batch_op.drop_column('published_at')
        batch_op.drop_column('updated_at')
        batch_op.drop_column('updated_by')
        batch_op.drop_column('created_by')
        batch_op.drop_column('not_helpful_count')
        batch_op.drop_column('helpful_count')
        batch_op.drop_column('view_count')
        batch_op.drop_column('status')
        batch_op.drop_column('tags')
        batch_op.drop_column('category_id')
        batch_op.drop_column('summary')