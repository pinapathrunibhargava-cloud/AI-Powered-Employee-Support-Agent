import math
from pathlib import Path
import uuid

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, joinedload

from core.config import get_settings
from core.exceptions import AuthorizationError, BusinessRuleError, ResourceNotFoundError
from models.employee import Employee, UserRole
from models.knowledge_base import (
    DocumentChunk,
    DocumentStatus,
    IndexingStatus,
    KnowledgeDocument,
)
from schemas.knowledge_base import (
    DocumentChunkPreviewResponse,
    KnowledgeDocumentDetailResponse,
    KnowledgeDocumentListResponse,
    KnowledgeDocumentResponse,
)
from services.document_processor import (
    DocumentProcessingError,
    DocumentValidationError,
    chunk_extraction,
    extract_document_text,
    validate_upload_payload,
)
from services.indexing_service import delete_document_from_index, index_document
from services.storage_service import (
    delete_document_files,
    has_extracted_artifact,
    read_original_file,
    save_extracted_artifact,
    save_original_file,
)

FORMAT_LABELS = {
    '.pdf': 'PDF',
    '.docx': 'DOCX',
    '.txt': 'TXT',
    '.md': 'Markdown',
}


def _to_document_response(
    doc: KnowledgeDocument,
    storage_dir: Path | str | None = None,
) -> KnowledgeDocumentResponse:
    return KnowledgeDocumentResponse(
        id=doc.id,
        title=doc.title,
        original_filename=doc.original_filename,
        category=doc.category,
        description=doc.description,
        file_extension=doc.file_extension,
        file_format=FORMAT_LABELS.get(
            doc.file_extension.lower(), doc.file_extension.lstrip('.').upper()
        ),
        file_size_bytes=doc.file_size_bytes,
        status=doc.status,
        page_count=doc.page_count,
        chunk_count=doc.chunk_count,
        extracted_text_length=doc.extracted_text_length,
        has_extracted_text=bool(
            doc.extracted_filename
            and doc.extracted_text_length > 0
            and has_extracted_artifact(doc.extracted_filename, storage_dir=storage_dir)
        ),
        processing_error=doc.processing_error,
        indexing_status=doc.indexing_status,
        indexed_chunk_count=doc.indexed_chunk_count,
        last_indexed_at=doc.last_indexed_at,
        indexing_error=doc.indexing_error,
        uploaded_by_id=doc.uploaded_by_id,
        uploaded_by_name=doc.uploaded_by.full_name if doc.uploaded_by else '',
        uploaded_at=doc.created_at,
        updated_at=doc.updated_at,
    )


def _derive_title(raw_title: str | None, sanitized_filename: str) -> str:
    cleaned = (raw_title or '').strip()
    if cleaned:
        if len(cleaned) > 200:
            raise BusinessRuleError('Document title must not exceed 200 characters.')
        return cleaned

    stem = Path(sanitized_filename).stem.replace('_', ' ').replace('-', ' ').strip()
    return (stem or 'Untitled Document')[:200]


def _normalize_category(category: str | None) -> str:
    cleaned = (category or '').strip()
    if not cleaned:
        raise BusinessRuleError('Document category is required.')
    if len(cleaned) > 100:
        raise BusinessRuleError('Document category must not exceed 100 characters.')
    return cleaned


def _process_document_record(
    db: Session,
    document: KnowledgeDocument,
    raw_bytes: bytes,
    storage_dir: Path | str | None = None,
) -> KnowledgeDocument:
    settings = get_settings()
    document.status = DocumentStatus.PROCESSING
    document.processing_error = None
    db.commit()

    written_extracted_filename: str | None = None
    try:
        extraction = extract_document_text(document.file_extension, raw_bytes)
        chunks = chunk_extraction(
            extraction,
            chunk_size=settings.kb_chunk_size,
            chunk_overlap=settings.kb_chunk_overlap,
        )

        extracted_payload = {
            'documentId': document.id,
            'title': document.title,
            'category': document.category,
            'originalFilename': document.original_filename,
            'pageCount': extraction.page_count,
            'normalizedText': extraction.normalized_text,
            'pages': [
                {'pageNumber': p.page_number, 'text': p.text}
                for p in extraction.pages
            ],
        }
        written_extracted_filename = save_extracted_artifact(
            document.id,
            extracted_payload,
            storage_dir=storage_dir,
        )

        db.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == document.id)
        )
        for chunk in chunks:
            db.add(
                DocumentChunk(
                    id=f'CHK-{uuid.uuid4().hex[:10].upper()}',
                    document_id=document.id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    char_count=chunk.char_count,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    category=document.category,
                    document_title=document.title,
                    source_filename=document.original_filename,
                )
            )

        document.extracted_filename = written_extracted_filename
        document.extracted_text_length = len(extraction.normalized_text)
        document.page_count = extraction.page_count
        document.chunk_count = len(chunks)
        document.status = DocumentStatus.PROCESSED
        document.processing_error = None
        db.commit()
        db.refresh(document)
        document = index_document(db, document.id)
        return document
    except Exception as exc:
        db.rollback()
        if written_extracted_filename:
            delete_document_files(
                storage_filename=None,
                extracted_filename=written_extracted_filename,
                storage_dir=storage_dir,
            )

        failed_doc = db.get(KnowledgeDocument, document.id)
        if failed_doc is not None:
            failed_doc.status = DocumentStatus.FAILED
            failed_doc.extracted_filename = None
            failed_doc.extracted_text_length = 0
            failed_doc.chunk_count = 0
            failed_doc.indexing_status = IndexingStatus.NOT_INDEXED
            failed_doc.indexed_chunk_count = 0
            failed_doc.indexing_error = None
            failed_doc.processing_error = (
                str(exc)[:1000]
                if isinstance(exc, DocumentProcessingError)
                else f'Document processing failed: {str(exc)[:900]}'
            )
            db.commit()
            db.refresh(failed_doc)
            return failed_doc
        raise


def upload_and_process_document(
    db: Session,
    hr_user: Employee,
    filename: str | None,
    content: bytes,
    category: str,
    title: str | None = None,
    description: str | None = None,
    storage_dir: Path | str | None = None,
) -> KnowledgeDocumentResponse:
    if hr_user.role != UserRole.HR:
        raise AuthorizationError('Only HR personnel can upload knowledge documents.')

    settings = get_settings()
    clean_category = _normalize_category(category)

    try:
        sanitized_name, extension = validate_upload_payload(
            raw_filename=filename,
            content=content,
            max_size_bytes=settings.kb_max_file_size_bytes,
        )
    except DocumentValidationError as exc:
        raise BusinessRuleError(str(exc)) from exc

    clean_title = _derive_title(title, sanitized_name)
    clean_description = description.strip() if description and description.strip() else None

    doc_id = f'DOC-{uuid.uuid4().hex[:8].upper()}'
    storage_filename = save_original_file(
        doc_id,
        extension,
        content,
        storage_dir=storage_dir,
    )

    document = KnowledgeDocument(
        id=doc_id,
        original_filename=sanitized_name,
        storage_filename=storage_filename,
        extracted_filename=None,
        file_extension=extension,
        file_size_bytes=len(content),
        title=clean_title,
        category=clean_category,
        description=clean_description,
        uploaded_by_id=hr_user.id,
        status=DocumentStatus.UPLOADED,
        extracted_text_length=0,
        page_count=None,
        chunk_count=0,
        processing_error=None,
    )

    try:
        db.add(document)
        db.commit()
    except Exception:
        db.rollback()
        delete_document_files(
            storage_filename=storage_filename,
            extracted_filename=None,
            storage_dir=storage_dir,
        )
        raise

    document = _process_document_record(
        db=db,
        document=document,
        raw_bytes=content,
        storage_dir=storage_dir,
    )
    loaded = db.execute(
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.uploaded_by))
        .where(KnowledgeDocument.id == document.id)
    ).scalar_one()
    return _to_document_response(loaded, storage_dir=storage_dir)


def list_documents(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    category: str | None = None,
    status: DocumentStatus | None = None,
    search: str | None = None,
    storage_dir: Path | str | None = None,
) -> KnowledgeDocumentListResponse:
    filters = []
    if category and category.strip():
        filters.append(KnowledgeDocument.category == category.strip())
    if status is not None:
        filters.append(KnowledgeDocument.status == status)
    if search and search.strip():
        pattern = f'%{search.strip()}%'
        filters.append(
            or_(
                KnowledgeDocument.title.ilike(pattern),
                KnowledgeDocument.original_filename.ilike(pattern),
                KnowledgeDocument.category.ilike(pattern),
            )
        )

    count_stmt = select(func.count()).select_from(KnowledgeDocument)
    list_stmt = (
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.uploaded_by))
        .order_by(KnowledgeDocument.created_at.desc())
    )
    for condition in filters:
        count_stmt = count_stmt.where(condition)
        list_stmt = list_stmt.where(condition)

    total = int(db.execute(count_stmt).scalar_one())
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size
    docs = list(db.execute(list_stmt.offset(offset).limit(page_size)).scalars().all())

    return KnowledgeDocumentListResponse(
        items=[_to_document_response(doc, storage_dir=storage_dir) for doc in docs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_document_details(
    db: Session,
    document_id: str,
    storage_dir: Path | str | None = None,
) -> KnowledgeDocumentDetailResponse:
    doc = db.execute(
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.uploaded_by))
        .where(KnowledgeDocument.id == document_id)
    ).scalar_one_or_none()
    if doc is None:
        raise ResourceNotFoundError(f'Knowledge document {document_id} not found.')

    chunks = list(
        db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
            .limit(5)
        )
        .scalars()
        .all()
    )

    base = _to_document_response(doc, storage_dir=storage_dir)
    return KnowledgeDocumentDetailResponse(
        **base.model_dump(),
        chunks_preview=[
            DocumentChunkPreviewResponse(
                id=chunk.id,
                chunk_index=chunk.chunk_index,
                char_count=chunk.char_count,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                content_preview=(
                    f'{chunk.content[:237]}...'
                    if len(chunk.content) > 240
                    else chunk.content
                ),
            )
            for chunk in chunks
        ],
    )


def delete_document(
    db: Session,
    document_id: str,
    hr_user: Employee,
    storage_dir: Path | str | None = None,
) -> None:
    if hr_user.role != UserRole.HR:
        raise AuthorizationError('Only HR personnel can delete knowledge documents.')

    doc = db.get(KnowledgeDocument, document_id)
    if doc is None:
        raise ResourceNotFoundError(f'Knowledge document {document_id} not found.')

    storage_filename = doc.storage_filename
    extracted_filename = doc.extracted_filename

    delete_document_from_index(document_id)

    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
    db.delete(doc)
    db.commit()

    delete_document_files(
        storage_filename=storage_filename,
        extracted_filename=extracted_filename,
        storage_dir=storage_dir,
    )


def retry_document_processing(
    db: Session,
    document_id: str,
    hr_user: Employee,
    storage_dir: Path | str | None = None,
) -> KnowledgeDocumentResponse:
    if hr_user.role != UserRole.HR:
        raise AuthorizationError('Only HR personnel can retry document processing.')

    doc = db.execute(
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.uploaded_by))
        .where(KnowledgeDocument.id == document_id)
    ).scalar_one_or_none()
    if doc is None:
        raise ResourceNotFoundError(f'Knowledge document {document_id} not found.')

    if doc.status == DocumentStatus.PROCESSED:
        raise BusinessRuleError(
            'Document has already been processed successfully.'
        )

    try:
        raw_bytes = read_original_file(doc.storage_filename, storage_dir=storage_dir)
    except FileNotFoundError as exc:
        doc.status = DocumentStatus.FAILED
        doc.processing_error = 'Source file is unavailable in storage; please re-upload.'
        db.commit()
        raise BusinessRuleError(doc.processing_error) from exc

    delete_document_from_index(doc.id)

    updated = _process_document_record(
        db=db,
        document=doc,
        raw_bytes=raw_bytes,
        storage_dir=storage_dir,
    )
    loaded = db.execute(
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.uploaded_by))
        .where(KnowledgeDocument.id == updated.id)
    ).scalar_one()
    return _to_document_response(loaded, storage_dir=storage_dir)
