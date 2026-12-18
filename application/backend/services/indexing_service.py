from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.exceptions import BusinessRuleError, ResourceNotFoundError
from models.knowledge_base import (
    DocumentChunk,
    DocumentStatus,
    IndexingStatus,
    KnowledgeDocument,
)
from schemas.knowledge_base import RebuildIndexResponse
from services.embedding_service import EmbeddingProvider, get_embedding_service
from services.vector_store_service import (
    VectorStoreService,
    get_vector_store_service,
    make_vector_id,
)


def _build_chunk_metadata(
    chunk: DocumentChunk,
    embedding_model: str,
    indexed_at_iso: str,
) -> dict[str, Any]:
    """Build ChromaDB-compatible metadata without nulls or employee PII."""
    metadata: dict[str, Any] = {
        'chunk_id': chunk.id,
        'document_id': chunk.document_id,
        'chunk_index': int(chunk.chunk_index),
        'document_title': chunk.document_title,
        'source_filename': chunk.source_filename,
        'category': chunk.category,
        'embedding_model': embedding_model,
        'indexed_at': indexed_at_iso,
    }
    if chunk.page_start is not None:
        metadata['page_start'] = int(chunk.page_start)
    if chunk.page_end is not None:
        metadata['page_end'] = int(chunk.page_end)
    return metadata


def index_document(
    db: Session,
    document_id: str,
    embedding_service: EmbeddingProvider | None = None,
    vector_store: VectorStoreService | None = None,
) -> KnowledgeDocument:
    """Embed persisted MySQL document_chunks and upsert them idempotently into ChromaDB."""
    doc = db.get(KnowledgeDocument, document_id)
    if doc is None:
        raise ResourceNotFoundError(f'Knowledge document {document_id} not found.')

    if doc.status != DocumentStatus.PROCESSED:
        raise BusinessRuleError(
            'Only documents with Processed extraction status can be indexed into the vector store.'
        )

    chunks = list(
        db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        .scalars()
        .all()
    )

    now = datetime.now(timezone.utc)
    if not chunks:
        doc.indexing_status = IndexingStatus.INDEXING_FAILED
        doc.indexed_chunk_count = 0
        doc.last_indexed_at = now
        doc.indexing_error = 'No persisted text chunks found for indexing.'
        db.commit()
        db.refresh(doc)
        return doc

    doc.indexing_status = IndexingStatus.INDEXING
    doc.indexing_error = None
    db.commit()

    embedder = embedding_service or get_embedding_service()
    store = vector_store or get_vector_store_service()

    try:
        texts = [chunk.content for chunk in chunks]
        embeddings = embedder.embed_documents(texts)
        indexed_at_iso = now.isoformat()
        ids = [make_vector_id(doc.id, chunk.chunk_index) for chunk in chunks]
        metadatas = [
            _build_chunk_metadata(chunk, embedder.model_name, indexed_at_iso)
            for chunk in chunks
        ]

        store.upsert_document_chunks(
            document_id=doc.id,
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

        doc.indexing_status = IndexingStatus.INDEXED
        doc.indexed_chunk_count = len(chunks)
        doc.last_indexed_at = now
        doc.indexing_error = None
        db.commit()
        db.refresh(doc)
        return doc
    except Exception as exc:
        db.rollback()
        failed_doc = db.get(KnowledgeDocument, document_id)
        if failed_doc is not None:
            failed_doc.indexing_status = IndexingStatus.INDEXING_FAILED
            failed_doc.indexed_chunk_count = 0
            failed_doc.last_indexed_at = now
            failed_doc.indexing_error = str(exc)[:1000]
            db.commit()
            db.refresh(failed_doc)
            return failed_doc
        raise


def delete_document_from_index(
    document_id: str,
    vector_store: VectorStoreService | None = None,
) -> None:
    store = vector_store or get_vector_store_service()
    store.delete_document_vectors(document_id)


def rebuild_vector_index(
    db: Session,
    embedding_service: EmbeddingProvider | None = None,
    vector_store: VectorStoreService | None = None,
) -> RebuildIndexResponse:
    """Reset the ChromaDB collection and re-index all Processed documents from MySQL."""
    embedder = embedding_service or get_embedding_service()
    store = vector_store or get_vector_store_service()
    store.reset_collection()

    processed_docs = list(
        db.execute(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.status == DocumentStatus.PROCESSED)
            .order_by(KnowledgeDocument.created_at.asc())
        )
        .scalars()
        .all()
    )

    indexed_count = 0
    failed_count = 0
    for doc in processed_docs:
        updated = index_document(
            db=db,
            document_id=doc.id,
            embedding_service=embedder,
            vector_store=store,
        )
        if updated.indexing_status == IndexingStatus.INDEXED:
            indexed_count += 1
        else:
            failed_count += 1

    return RebuildIndexResponse(
        total_processed_documents=len(processed_docs),
        indexed_documents=indexed_count,
        failed_documents=failed_count,
        total_vectors=store.count_vectors(),
    )
