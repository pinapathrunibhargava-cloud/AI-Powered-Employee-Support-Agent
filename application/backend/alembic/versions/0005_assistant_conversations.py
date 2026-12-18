"""Add assistant_conversations and assistant_messages tables for persistent chat history.

Revision ID: 0005_assistant_conversations
Revises: 0004_pending_agent_actions
Create Date: 2026-12-17
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0005_assistant_conversations'
down_revision: Union[str, None] = '0004_pending_agent_actions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'assistant_conversations',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('employee_id', sa.String(length=36), nullable=False),
        sa.Column(
            'title',
            sa.String(length=120),
            nullable=False,
            server_default='New Support Conversation',
        ),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['employee_id'], ['employees.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_assistant_conversations_employee_id'),
        'assistant_conversations',
        ['employee_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_assistant_conversations_updated_at'),
        'assistant_conversations',
        ['updated_at'],
        unique=False,
    )

    op.create_table(
        'assistant_messages',
        sa.Column('id', sa.String(length=64), nullable=False),
        sa.Column('conversation_id', sa.String(length=64), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('response_type', sa.String(length=40), nullable=True),
        sa.Column('retrieval_status', sa.String(length=40), nullable=True),
        sa.Column(
            'is_fallback_notice',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column(
            'used_knowledge_base',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['conversation_id'],
            ['assistant_conversations.id'],
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_assistant_messages_conversation_id'),
        'assistant_messages',
        ['conversation_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_assistant_messages_created_at'),
        'assistant_messages',
        ['created_at'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f('ix_assistant_messages_created_at'),
        table_name='assistant_messages',
    )
    op.drop_index(
        op.f('ix_assistant_messages_conversation_id'),
        table_name='assistant_messages',
    )
    op.drop_table('assistant_messages')

    op.drop_index(
        op.f('ix_assistant_conversations_updated_at'),
        table_name='assistant_conversations',
    )
    op.drop_index(
        op.f('ix_assistant_conversations_employee_id'),
        table_name='assistant_conversations',
    )
    op.drop_table('assistant_conversations')
