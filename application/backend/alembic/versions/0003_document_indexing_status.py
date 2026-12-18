"""Add vector indexing status tracking columns to knowledge_documents.

Revision ID: 0003_document_indexing_status
Revises: 0002_knowledge_base_tables
Create Date: 2026-12-17
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0003_document_indexing_status'
down_revision: Union[str, None] = '0002_knowledge_base_tables'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'knowledge_documents',
        sa.Column(
            'indexing_status',
            sa.Enum(
                'Not Indexed',
                'Indexing',
                'Indexed',
                'Indexing Failed',
                name='indexing_status_enum',
            ),
            nullable=False,
            server_default='Not Indexed',
        ),
    )
    op.add_column(
        'knowledge_documents',
        sa.Column(
            'indexed_chunk_count',
            sa.Integer(),
            nullable=False,
            server_default='0',
        ),
    )
    op.add_column(
        'knowledge_documents',
        sa.Column('last_indexed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        'knowledge_documents',
        sa.Column('indexing_error', sa.Text(), nullable=True),
    )
    op.create_index(
        op.f('ix_knowledge_documents_indexing_status'),
        'knowledge_documents',
        ['indexing_status'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f('ix_knowledge_documents_indexing_status'),
        table_name='knowledge_documents',
    )
    op.drop_column('knowledge_documents', 'indexing_error')
    op.drop_column('knowledge_documents', 'last_indexed_at')
    op.drop_column('knowledge_documents', 'indexed_chunk_count')
    op.drop_column('knowledge_documents', 'indexing_status')
