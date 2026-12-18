from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from api.deps import require_hr
from core.config import get_settings
from db.session import get_db
from models.employee import Employee
from models.knowledge_base import DocumentStatus, KnowledgeDocument
from schemas.common import MessageResponse
from schemas.knowledge_base import (
    KnowledgeDocumentDetailResponse,
    KnowledgeDocumentListResponse,
    KnowledgeDocumentResponse,
    RebuildIndexResponse,
)
from services.indexing_service import index_document, rebuild_vector_index
from services.knowledge_base_service import (
    _to_document_response,
    delete_document,
    get_document_details,
    list_documents,
    retry_document_processing,
    upload_and_process_document,
)

router = APIRouter(
    prefix='/hr/knowledge-base/documents',
    tags=['HR - Knowledge Base'],
)


@router.post(
    '',
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_knowledge_document(
    file: UploadFile = File(...),
    category: str = Form(...),
    title: str | None = Form(default=None),
    description: str | None = Form(default=None),
    current_hr: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    """Upload, validate, extract, chunk, and vector-index a company document (HR only)."""
    settings = get_settings()
    raw_bytes = await file.read(settings.kb_max_file_size_bytes + 1)
    return upload_and_process_document(
        db=db,
        hr_user=current_hr,
        filename=file.filename,
        content=raw_bytes,
        category=category,
        title=title,
        description=description,
    )


@router.get('', response_model=KnowledgeDocumentListResponse)
def list_knowledge_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias='pageSize'),
    category: str | None = Query(default=None),
    status_filter: DocumentStatus | None = Query(default=None, alias='status'),
    search: str | None = Query(default=None),
    _: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentListResponse:
    """List uploaded company knowledge documents with pagination and filters (HR only)."""
    return list_documents(
        db=db,
        page=page,
        page_size=page_size,
        category=category,
        status=status_filter,
        search=search,
    )


@router.post('/rebuild-index', response_model=RebuildIndexResponse)
def rebuild_knowledge_vector_index(
    _: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> RebuildIndexResponse:
    """Reset and rebuild the persistent ChromaDB collection from Processed MySQL chunks (HR only)."""
    return rebuild_vector_index(db=db)


@router.get('/{document_id}', response_model=KnowledgeDocumentDetailResponse)
def get_knowledge_document_details(
    document_id: str,
    _: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentDetailResponse:
    """Retrieve metadata, processing/indexing status, and chunk previews for one document (HR only)."""
    return get_document_details(db=db, document_id=document_id)


@router.delete('/{document_id}', response_model=MessageResponse)
def delete_knowledge_document(
    document_id: str,
    current_hr: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a knowledge document, its database chunks, stored files, and vectors (HR only)."""
    delete_document(db=db, document_id=document_id, hr_user=current_hr)
    return MessageResponse(message=f'Document {document_id} deleted successfully.')


@router.post('/{document_id}/retry', response_model=KnowledgeDocumentResponse)
def retry_knowledge_document(
    document_id: str,
    current_hr: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    """Retry extraction, chunking, and vector indexing for a failed document (HR only)."""
    return retry_document_processing(
        db=db,
        document_id=document_id,
        hr_user=current_hr,
    )


@router.post('/{document_id}/index', response_model=KnowledgeDocumentResponse)
def reindex_knowledge_document(
    document_id: str,
    _: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    """Generate embeddings and upsert chunks into ChromaDB for an already Processed document (HR only)."""
    updated = index_document(db=db, document_id=document_id)
    loaded = db.execute(
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.uploaded_by))
        .where(KnowledgeDocument.id == updated.id)
    ).scalar_one()
    return _to_document_response(loaded)
