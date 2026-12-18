import enum
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class DocumentStatus(str, enum.Enum):
    UPLOADED = 'Uploaded'
    PROCESSING = 'Processing'
    PROCESSED = 'Processed'
    FAILED = 'Failed'


class IndexingStatus(str, enum.Enum):
    NOT_INDEXED = 'Not Indexed'
    INDEXING = 'Indexing'
    INDEXED = 'Indexed'
    INDEXING_FAILED = 'Indexing Failed'


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class KnowledgeDocument(Base):
    """Approved organizational knowledge document managed by HR."""

    __tablename__ = 'knowledge_documents'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_filename: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True
    )
    extracted_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_extension: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='RESTRICT'),
        nullable=False,
        index=True,
    )
    status: Mapped[DocumentStatus] = mapped_column(
        SAEnum(
            DocumentStatus,
            name='document_status_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=DocumentStatus.UPLOADED,
        index=True,
    )
    extracted_text_length: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    indexing_status: Mapped[IndexingStatus] = mapped_column(
        SAEnum(
            IndexingStatus,
            name='indexing_status_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=IndexingStatus.NOT_INDEXED,
        index=True,
    )
    indexed_chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_indexed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    indexing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    uploaded_by: Mapped['Employee'] = relationship(
        'Employee',
        foreign_keys=[uploaded_by_id],
        back_populates='uploaded_documents',
    )
    chunks: Mapped[list['DocumentChunk']] = relationship(
        'DocumentChunk',
        back_populates='document',
        cascade='all, delete-orphan',
        order_by='DocumentChunk.chunk_index',
    )


class DocumentChunk(Base):
    """Deterministic text chunk derived from an ingested knowledge document for Phase 4B RAG."""

    __tablename__ = 'document_chunks'
    __table_args__ = (
        UniqueConstraint(
            'document_id', 'chunk_index', name='uq_document_chunks_doc_idx'
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('knowledge_documents.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False)
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    document_title: Mapped[str] = mapped_column(String(200), nullable=False)
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    document: Mapped['KnowledgeDocument'] = relationship(
        'KnowledgeDocument',
        back_populates='chunks',
    )
