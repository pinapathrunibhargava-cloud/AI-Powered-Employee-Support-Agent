"""Add pending_agent_actions table for Phase 5B controlled confirmation workflow.

Revision ID: 0004_pending_agent_actions
Revises: 0003_document_indexing_status
Create Date: 2026-12-17
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0004_pending_agent_actions'
down_revision: Union[str, None] = '0003_document_indexing_status'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'pending_agent_actions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('employee_id', sa.String(length=36), nullable=False),
        sa.Column('conversation_id', sa.String(length=120), nullable=True),
        sa.Column('tool_name', sa.String(length=64), nullable=False),
        sa.Column(
            'action_type',
            sa.Enum('leave_request', 'hr_ticket', name='pending_action_type_enum'),
            nullable=False,
        ),
        sa.Column('payload_json', sa.Text(), nullable=False),
        sa.Column('payload_hmac', sa.String(length=64), nullable=False),
        sa.Column('summary_fields_json', sa.Text(), nullable=False),
        sa.Column(
            'status',
            sa.Enum(
                'Pending',
                'Confirmed',
                'Executed',
                'Cancelled',
                'Expired',
                'Failed',
                name='pending_action_status_enum',
            ),
            nullable=False,
            server_default='Pending',
        ),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('confirmed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('execution_result_ref', sa.String(length=64), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['employee_id'], ['employees.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_pending_agent_actions_employee_id'),
        'pending_agent_actions',
        ['employee_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_pending_agent_actions_conversation_id'),
        'pending_agent_actions',
        ['conversation_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_pending_agent_actions_status'),
        'pending_agent_actions',
        ['status'],
        unique=False,
    )
    op.create_index(
        op.f('ix_pending_agent_actions_expires_at'),
        'pending_agent_actions',
        ['expires_at'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f('ix_pending_agent_actions_expires_at'),
        table_name='pending_agent_actions',
    )
    op.drop_index(
        op.f('ix_pending_agent_actions_status'),
        table_name='pending_agent_actions',
    )
    op.drop_index(
        op.f('ix_pending_agent_actions_conversation_id'),
        table_name='pending_agent_actions',
    )
    op.drop_index(
        op.f('ix_pending_agent_actions_employee_id'),
        table_name='pending_agent_actions',
    )
    op.drop_table('pending_agent_actions')
