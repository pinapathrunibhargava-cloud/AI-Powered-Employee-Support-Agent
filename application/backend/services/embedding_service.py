from threading import Lock
from typing import Protocol

from core.config import get_settings
from core.exceptions import AppError


class EmbeddingError(AppError):
    """Raised when local embedding generation fails or model loading fails."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, status_code=503)


class EmbeddingProvider(Protocol):
    """Protocol implemented by EmbeddingService and lightweight test doubles."""

    model_name: str

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...

    def get_embedding_dimension(self) -> int: ...


_MODEL_LOCK = Lock()
_MODEL_CACHE: dict[tuple[str, str], object] = {}


def _load_sentence_transformer(model_name: str, device: str):
    key = (model_name, device)
    with _MODEL_LOCK:
        cached = _MODEL_CACHE.get(key)
        if cached is not None:
            return cached

        try:
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer(model_name, device=device)
        except Exception as exc:
            raise EmbeddingError(
                f'Unable to load embedding model "{model_name}": {exc}'
            ) from exc

        _MODEL_CACHE[key] = model
        return model


class EmbeddingService:
    """CPU-compatible embedding generator backed by SentenceTransformers."""

    def __init__(
        self,
        model_name: str | None = None,
        device: str | None = None,
    ) -> None:
        settings = get_settings()
        self.model_name = model_name or settings.embedding_model
        self.device = device or settings.embedding_device

    def _get_model(self):
        return _load_sentence_transformer(self.model_name, self.device)

    def get_embedding_dimension(self) -> int:
        model = self._get_model()
        dim = model.get_sentence_embedding_dimension()
        if dim is None:
            raise EmbeddingError('Embedding model did not report an output dimension.')
        return int(dim)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._get_model()
        try:
            vectors = model.encode(
                texts,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            return vectors.tolist()
        except Exception as exc:
            raise EmbeddingError(f'Failed to generate document embeddings: {exc}') from exc

    def embed_query(self, text: str) -> list[float]:
        cleaned = text.strip()
        if not cleaned:
            raise EmbeddingError('Cannot generate embedding for an empty query.')
        model = self._get_model()
        try:
            vector = model.encode(
                cleaned,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
            return vector.tolist()
        except Exception as exc:
            raise EmbeddingError(f'Failed to generate query embedding: {exc}') from exc


def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()
