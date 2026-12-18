"""Add knowledge_documents and document_chunks tables for Phase 4A document ingestion.

Revision ID: 0002_knowledge_base_tables
Revises: 0001_initial_schema
Create Date: 2026-12-17
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0002_knowledge_base_tables'
down_revision: Union[str, None] = '0001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'knowledge_documents',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('original_filename', sa.String(length=255), nullable=False),
        sa.Column('storage_filename', sa.String(length=255), nullable=False),
        sa.Column('extracted_filename', sa.String(length=255), nullable=True),
        sa.Column('file_extension', sa.String(length=16), nullable=False),
        sa.Column('file_size_bytes', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('uploaded_by_id', sa.String(length=36), nullable=False),
        sa.Column(
            'status',
            sa.Enum(
                'Uploaded',
                'Processing',
                'Processed',
                'Failed',
                name='document_status_enum',
            ),
            nullable=False,
        ),
        sa.Column('extracted_text_length', sa.Integer(), nullable=False),
        sa.Column('page_count', sa.Integer(), nullable=True),
        sa.Column('chunk_count', sa.Integer(), nullable=False),
        sa.Column('processing_error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['uploaded_by_id'], ['employees.id'], ondelete='RESTRICT'
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('storage_filename'),
    )
    op.create_index(
        op.f('ix_knowledge_documents_category'),
        'knowledge_documents',
        ['category'],
        unique=False,
    )
    op.create_index(
        op.f('ix_knowledge_documents_status'),
        'knowledge_documents',
        ['status'],
        unique=False,
    )
    op.create_index(
        op.f('ix_knowledge_documents_uploaded_by_id'),
        'knowledge_documents',
        ['uploaded_by_id'],
        unique=False,
    )

    op.create_table(
        'document_chunks',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('document_id', sa.String(length=36), nullable=False),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('char_count', sa.Integer(), nullable=False),
        sa.Column('page_start', sa.Integer(), nullable=True),
        sa.Column('page_end', sa.Integer(), nullable=True),
        sa.Column('category', sa.String(length=100), nullable=False),
        sa.Column('document_title', sa.String(length=200), nullable=False),
        sa.Column('source_filename', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['document_id'], ['knowledge_documents.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'document_id', 'chunk_index', name='uq_document_chunks_doc_idx'
        ),
    )
    op.create_index(
        op.f('ix_document_chunks_category'),
        'document_chunks',
        ['category'],
        unique=False,
    )
    op.create_index(
        op.f('ix_document_chunks_document_id'),
        'document_chunks',
        ['document_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_document_chunks_document_id'), table_name='document_chunks')
    op.drop_index(op.f('ix_document_chunks_category'), table_name='document_chunks')
    op.drop_table('document_chunks')

    op.drop_index(
        op.f('ix_knowledge_documents_uploaded_by_id'),
        table_name='knowledge_documents',
    )
    op.drop_index(
        op.f('ix_knowledge_documents_status'), table_name='knowledge_documents'
    )
    op.drop_index(
        op.f('ix_knowledge_documents_category'), table_name='knowledge_documents'
    )
    op.drop_table('knowledge_documents')
