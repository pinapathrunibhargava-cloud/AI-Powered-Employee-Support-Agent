from datetime import datetime

from models.knowledge_base import DocumentStatus, IndexingStatus
from schemas.common import CamelModel


class DocumentChunkPreviewResponse(CamelModel):
    id: str
    chunk_index: int
    char_count: int
    page_start: int | None = None
    page_end: int | None = None
    content_preview: str


class KnowledgeDocumentResponse(CamelModel):
    id: str
    title: str
    original_filename: str
    category: str
    description: str | None = None
    file_extension: str
    file_format: str
    file_size_bytes: int
    status: DocumentStatus
    page_count: int | None = None
    chunk_count: int
    extracted_text_length: int
    has_extracted_text: bool
    processing_error: str | None = None
    indexing_status: IndexingStatus = IndexingStatus.NOT_INDEXED
    indexed_chunk_count: int = 0
    last_indexed_at: datetime | None = None
    indexing_error: str | None = None
    uploaded_by_id: str
    uploaded_by_name: str
    uploaded_at: datetime
    updated_at: datetime


class KnowledgeDocumentDetailResponse(KnowledgeDocumentResponse):
    chunks_preview: list[DocumentChunkPreviewResponse] = []


class KnowledgeDocumentListResponse(CamelModel):
    items: list[KnowledgeDocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class RebuildIndexResponse(CamelModel):
    total_processed_documents: int
    indexed_documents: int
    failed_documents: int
    total_vectors: int
