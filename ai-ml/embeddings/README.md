# Embeddings — Configuration and Role

- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (configured via `EMBEDDING_MODEL` in [`application/backend/core/config.py`](../../application/backend/core/config.py)).
- **Execution**: Local CPU inference (`embedding_device='cpu'`) via [`application/backend/services/embedding_service.py`](../../application/backend/services/embedding_service.py).
- **Vector Format**: `384`-dimensional vectors with `normalize_embeddings=True` (L2-normalized for cosine similarity).
- **Caching**: Thread-safe in-process model cache (`_MODEL_CACHE` + `_MODEL_LOCK`) avoids reloading weights across requests.
- **Pipeline Role**: Encodes `DocumentChunk` records during HR knowledge indexing (`indexing_service.py`) and employee queries during retrieval (`rag_service.py`), storing vectors in ChromaDB collection `employee_support_knowledge`.
- **No Custom Training**: Uses off-the-shelf pre-trained weights; no custom embedding model training or fine-tuning is performed.

For full RAG architecture details, see [RAG Design](../rag/rag-design.md).
