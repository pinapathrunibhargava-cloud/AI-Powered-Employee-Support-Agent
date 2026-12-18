from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from core.config import get_settings
from core.exceptions import AppError


class VectorStoreError(AppError):
    """Raised when persistent ChromaDB initialization, indexing, or retrieval fails."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, status_code=503)


@dataclass(frozen=True)
class VectorSearchMatch:
    vector_id: str
    chunk_id: str
    document_id: str
    chunk_index: int
    document_title: str
    source_filename: str
    category: str
    page_start: int | None
    page_end: int | None
    content: str
    score: float
    distance: float
    embedding_model: str
    indexed_at: str


def make_vector_id(document_id: str, chunk_index: int) -> str:
    """Build deterministic vector ID so re-indexing never leaves stale duplicates."""
    return f'{document_id}::chunk_{chunk_index}'


class VectorStoreService:
    """Persistent ChromaDB repository for approved organizational knowledge chunks."""

    def __init__(
        self,
        persist_directory: Path | str | None = None,
        collection_name: str | None = None,
    ) -> None:
        settings = get_settings()
        raw_dir = (
            persist_directory
            if persist_directory is not None
            else settings.chroma_persist_directory
        )
        self.persist_directory = Path(raw_dir).resolve()
        self.collection_name = collection_name or settings.chroma_collection_name
        self._client: chromadb.ClientAPI | None = None

    def _get_client(self) -> chromadb.ClientAPI:
        if self._client is not None:
            return self._client
        try:
            self.persist_directory.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(
                path=str(self.persist_directory),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            return self._client
        except Exception as exc:
            raise VectorStoreError(
                f'Vector database is currently unavailable: {exc}'
            ) from exc

    def _get_collection(self):
        client = self._get_client()
        try:
            return client.get_or_create_collection(
                name=self.collection_name,
                metadata={'hnsw:space': 'cosine'},
            )
        except Exception as exc:
            raise VectorStoreError(
                f'Unable to access vector collection "{self.collection_name}": {exc}'
            ) from exc

    def count_vectors(self) -> int:
        collection = self._get_collection()
        try:
            return int(collection.count())
        except Exception as exc:
            raise VectorStoreError(f'Unable to inspect vector count: {exc}') from exc

    def upsert_document_chunks(
        self,
        document_id: str,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        if len({len(ids), len(embeddings), len(documents), len(metadatas)}) != 1:
            raise VectorStoreError(
                'Vector payload lists (ids, embeddings, documents, metadatas) must have equal lengths.'
            )

        collection = self._get_collection()
        try:
            # Remove prior vectors for this document first so shorter re-chunked docs leave no stale tail vectors
            collection.delete(where={'document_id': document_id})
            if ids:
                collection.upsert(
                    ids=ids,
                    embeddings=embeddings,
                    documents=documents,
                    metadatas=metadatas,
                )
        except Exception as exc:
            raise VectorStoreError(
                f'Failed to store document vectors in ChromaDB: {exc}'
            ) from exc

    def delete_document_vectors(self, document_id: str) -> None:
        collection = self._get_collection()
        try:
            collection.delete(where={'document_id': document_id})
        except Exception as exc:
            raise VectorStoreError(
                f'Failed to remove vectors for document {document_id}: {exc}'
            ) from exc

    def reset_collection(self) -> None:
        client = self._get_client()
        try:
            try:
                client.delete_collection(name=self.collection_name)
            except Exception:
                pass
            client.get_or_create_collection(
                name=self.collection_name,
                metadata={'hnsw:space': 'cosine'},
            )
        except Exception as exc:
            raise VectorStoreError(
                f'Failed to reset vector collection "{self.collection_name}": {exc}'
            ) from exc

    def query_similar(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        category: str | None = None,
    ) -> list[VectorSearchMatch]:
        collection = self._get_collection()
        try:
            total = int(collection.count())
            if total == 0:
                return []

            n_results = max(1, min(top_k, total))
            where_filter = (
                {'category': category.strip()}
                if category and category.strip()
                else None
            )
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_filter,
                include=['documents', 'metadatas', 'distances'],
            )
        except Exception as exc:
            raise VectorStoreError(
                f'Failed to query vector knowledge base: {exc}'
            ) from exc

        ids_list = (results.get('ids') or [[]])[0]
        docs_list = (results.get('documents') or [[]])[0]
        metas_list = (results.get('metadatas') or [[]])[0]
        distances_list = (results.get('distances') or [[]])[0]

        matches: list[VectorSearchMatch] = []
        for idx, vector_id in enumerate(ids_list):
            meta = metas_list[idx] or {}
            distance = float(distances_list[idx])
            cosine_similarity = max(-1.0, min(1.0, 1.0 - distance))
            raw_page_start = meta.get('page_start')
            raw_page_end = meta.get('page_end')
            matches.append(
                VectorSearchMatch(
                    vector_id=str(vector_id),
                    chunk_id=str(meta.get('chunk_id', '')),
                    document_id=str(meta.get('document_id', '')),
                    chunk_index=int(meta.get('chunk_index', 0)),
                    document_title=str(meta.get('document_title', '')),
                    source_filename=str(meta.get('source_filename', '')),
                    category=str(meta.get('category', '')),
                    page_start=int(raw_page_start)
                    if isinstance(raw_page_start, int)
                    else None,
                    page_end=int(raw_page_end)
                    if isinstance(raw_page_end, int)
                    else None,
                    content=str(docs_list[idx] or ''),
                    score=cosine_similarity,
                    distance=distance,
                    embedding_model=str(meta.get('embedding_model', '')),
                    indexed_at=str(meta.get('indexed_at', '')),
                )
            )
        return matches


def get_vector_store_service() -> VectorStoreService:
    return VectorStoreService()
