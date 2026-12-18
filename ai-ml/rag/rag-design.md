# Retrieval-Augmented Generation (RAG) — Architecture and Implementation

## 1. Overview and Purpose

The Retrieval-Augmented Generation (RAG) pipeline grounds the Employee AI Assistant in approved organizational knowledge uploaded by HR personnel. Rather than relying on parametric model memory for company policies, onboarding steps, IT setup procedures, or internal workflows, the backend extracts, chunks, embeds, and indexes approved documents into ChromaDB and supplies bounded source excerpts to Groq (`openai/gpt-oss-120b`) with inline citation tracking.

## 2. RAG Architecture in the Employee Support Agent

```mermaid
flowchart LR
    HR["HR Upload (PDF/DOCX/MD/TXT)"] --> VAL["document_processor.py\nValidation & Extraction"]
    VAL --> CHUNK["Chunking\n1000 chars / 150 overlap"]
    CHUNK --> MYSQL["MySQL\nknowledge_documents & document_chunks"]
    MYSQL --> EMB["embedding_service.py\nall-MiniLM-L6-v2 (384-d CPU)"]
    EMB --> CHROMA["vector_store_service.py\nChromaDB (employee_support_knowledge)"]
    Q["Employee Question"] --> QEMB["Query Embedding"]
    QEMB --> RET["rag_service.py\nCosine Retrieval (top_k=5, >=0.35)"]
    CHROMA --> RET
    RET --> CTX["Context Builder\n<=8000 chars, <=2 primary/doc"]
    CTX --> GROQ["groq_service.py\nGroq openai/gpt-oss-120b"]
    GROQ --> RESP["Grounded Answer + Source Citations"]
```

## 3. End-to-End Processing Flow

Each stage has a distinct responsibility; **ChromaDB never generates answers**—it stores and searches embeddings while Groq generates natural-language responses solely from retrieved context:

1. **Document Ingestion**: HR uploads a file (`POST /api/v1/hr/knowledge-base/documents`), validated and persisted to disk (`storage_service.py`) and MySQL (`knowledge_documents`).
2. **Text Extraction & Chunking**: `document_processor.py` extracts normalized text and splits it into overlapping `DocumentChunk` rows (`document_chunks` table).
3. **Embedding Generation**: `embedding_service.py` encodes chunk text into 384-dimensional normalized vectors using `sentence-transformers/all-MiniLM-L6-v2` on CPU.
4. **Vector Indexing**: `indexing_service.py` upserts embeddings and non-PII metadata into persistent ChromaDB (`employee_support_knowledge`) using deterministic vector IDs.
5. **Similarity Retrieval**: On an employee query, `rag_service.py` embeds the query and searches ChromaDB by cosine similarity (`top_k=5`, threshold `0.35`).
6. **Context Construction**: Selected chunks are sanitized, deduplicated (max 2 primary chunks per document), and formatted into bounded `[SOURCE]` blocks (`<= 8,000` chars).
7. **LLM Answer Generation**: `groq_service.py` sends the system rules, sanitized history, and `[SOURCE]` context to Groq (`openai/gpt-oss-120b`) to produce a grounded answer with `SourceCitationResponse` metadata.

## 4. Supported Document Formats

- **Allowed Extensions** (`SUPPORTED_EXTENSIONS` in `document_processor.py`): `.pdf`, `.docx`, `.txt`, `.md`.
- **Maximum File Size**: `15 MB` (`kb_max_file_size_mb=15` in `application/backend/core/config.py`).
- **Unsupported Formats**: Executables, images, binaries, and 0-byte files are rejected with `DocumentValidationError` (`422`). Scanned/image-only PDFs without extractable text raise `DocumentProcessingError` (no OCR/vision pipeline is implemented).

## 5. Document Ingestion and Validation

- Filenames are sanitized against path traversal (`sanitize_original_filename`).
- File signatures and non-empty payloads are validated before saving originals and extracted JSON metadata.
- Duplicate filenames are permitted as distinct versioned records with unique document IDs.

## 6. Text Extraction and Normalization

- **PDF (`.pdf`)**: Page-by-page extraction via `pypdf.PdfReader`, preserving `page_number` metadata (`page_start`, `page_end`).
- **Word (`.docx`)**: Paragraph/table extraction via `python-docx`.
- **Plain Text / Markdown (`.txt`, `.md`)**: UTF-8 / CP1252 decoding with whitespace normalization (`page_start` / `page_end` remain `None`—page numbers are never invented).

## 7. Chunking Strategy and Configuration

Configured in `application/backend/core/config.py`:
- **Chunk Size (`kb_chunk_size`)**: `1,000` characters.
- **Chunk Overlap (`kb_chunk_overlap`)**: `150` characters.
- Chunks persist in MySQL `document_chunks` with sequential `chunk_index`, `char_count`, `document_title`, `source_filename`, `category`, and optional `page_start`/`page_end`.

## 8. Embedding Generation

Implemented in `application/backend/services/embedding_service.py`:
- **Model**: `sentence-transformers/all-MiniLM-L6-v2` (configured via `EMBEDDING_MODEL`).
- **Device**: CPU (`embedding_device='cpu'`).
- **Vector Properties**: `384`-dimensional vectors with `normalize_embeddings=True` (L2-normalized for cosine similarity).
- **Caching**: Thread-safe in-process cache (`_MODEL_CACHE` guarded by `_MODEL_LOCK`) avoids reloading weights per request.

## 9. ChromaDB Vector Storage

Implemented in `application/backend/services/vector_store_service.py`:
- **Client**: `chromadb.PersistentClient` (`anonymized_telemetry=False`) persisted under `CHROMA_PERSIST_DIRECTORY`.
- **Collection**: `employee_support_knowledge` with `metadata={'hnsw:space': 'cosine'}`.
- **Deterministic Vector IDs**: `make_vector_id(document_id, chunk_index)` produces `{document_id}::chunk_{chunk_index}` so re-indexing overwrites cleanly without orphan vectors.
- **Stored Metadata** (`_build_chunk_metadata` in `indexing_service.py`): `chunk_id`, `document_id`, `chunk_index`, `document_title`, `source_filename`, `category`, `embedding_model`, `indexed_at`, and optional `page_start`/`page_end` (no employee PII).

## 10. Document Indexing and Re-Indexing Behavior

- `indexing_service.index_document` transitions `KnowledgeDocument.indexing_status` through `Indexing` -> `Indexed` (or `IndexingFailed` if chunking/embedding fails).
- Deleting a document removes its vectors from ChromaDB and its records from MySQL.
- Full index rebuilds (`RebuildIndexResponse`) re-embed all `Processed` documents idempotently.
- **Document Corpus Distinction**:
  - **Offline QA Evaluation Corpus**: `5` sample Markdown files under `application/data/sample/` (`01`–`05`, `11` chunks in QA Stage 3 evaluation).
  - **Live UAT Corpus**: `6` plain-text Acme Enterprise `.txt` documents (`qa-automation/test-data/uat-knowledge-documents/01`–`06`) uploaded via the HR Dashboard, totaling `103` indexed chunks in the deployed ChromaDB instance.

## 11. Query Processing and Retrieval

On each employee turn, `rag_service.retrieve_grounded_context` checks `vector_store.count_vectors()`. If `0`, it immediately returns `empty_knowledge_base`. Otherwise, it embeds the query via `EmbeddingService.embed_query` and queries ChromaDB.

## 12. Similarity Search and Retrieval Configuration

| Parameter | Setting / Constant | Value |
|---|---|---|
| Top-K candidates (`RAG_TOP_K`) | `settings.rag_top_k` | `5` |
| Relevance threshold (`RAG_RELEVANCE_THRESHOLD`) | `settings.rag_relevance_threshold` | `0.35` (cosine similarity) |
| Primary chunks per document | `MAX_CHUNKS_PER_DOCUMENT_PRIMARY` | `2` |
| Maximum context budget | `MAX_CONTEXT_CHARS` | `8,000` characters |

## 13. Context Construction and Source Selection

- `_select_diverse_matches` prioritizes up to `2` chunks per document before filling remaining `top_k` slots from overflow, preventing a single long document from crowding out other relevant policies.
- `build_rag_context_and_citations` wraps chunk text in `<<<UNTRUSTED_DOCUMENT_CONTENT>>>` delimiters (after neutralizing spoofed delimiters via `_sanitize_untrusted_text`) and stops adding blocks once `MAX_CONTEXT_CHARS` (`8,000`) is reached.

## 14. Groq-Powered Answer Generation

- Implemented in `application/backend/services/groq_service.py` using the official `groq` Python SDK (`groq>=0.13.0`).
- **Model**: `openai/gpt-oss-120b` (`groq_temperature=0.2`, `groq_timeout_seconds=30.0`).
- `RAG_SYSTEM_PROMPT` instructs the model to answer strictly from `[SOURCE]` excerpts, cite document titles/pages, and refuse unsupported claims.

## 15. Grounding and Hallucination Mitigation

- Temperature is kept low (`0.2`) for factual consistency.
- Relevance threshold (`0.35`) filters weak matches before prompting.
- System prompt explicitly prohibits inventing numbers, dates, or policies and requires neutral reporting if two sources conflict.

## 16. Source Citation Generation and Presentation

- Citations (`SourceCitationResponse`) are constructed **only** for chunks actually included in the bounded prompt context and deduplicated by source document/location.
- In the frontend (`SourceCitationList.tsx`), citations render under **Source References**, collapsed by default (`aria-expanded="false"`) and independently expandable/collapsible per assistant message.

## 17. Handling Unavailable Information and Empty Knowledge Bases

- `RetrievalStatus` values (`rag_service.py`):
  - `success`: At least one chunk passed `0.35` similarity and entered context.
  - `no_relevant_information`: Vectors exist, but none met `0.35`; returns a safe fallback notice instead of guessing.
  - `empty_knowledge_base`: ChromaDB collection has `0` vectors; returns an explicit empty-KB notice.

## 18. Integration with Persistent Assistant Conversations

- RAG answers and their `citations`, `retrievalStatus`, `usedKnowledgeBase`, and `isFallbackNotice` flags are serialized into `assistant_messages.metadata_json` via `conversation_service.py` (`0005_assistant_conversations`), preserving citations across page reloads and logout/login.

## 19. Actual Technologies and Backend Modules

| Module | Responsibility |
|---|---|
| [`application/backend/services/document_processor.py`](../../application/backend/services/document_processor.py) | Format validation, PDF/DOCX/TXT/MD extraction, chunking (`1000`/`150`) |
| [`application/backend/services/embedding_service.py`](../../application/backend/services/embedding_service.py) | CPU SentenceTransformers (`all-MiniLM-L6-v2`, 384-d L2-normalized) |
| [`application/backend/services/vector_store_service.py`](../../application/backend/services/vector_store_service.py) | Persistent ChromaDB (`employee_support_knowledge`, cosine HNSW) |
| [`application/backend/services/indexing_service.py`](../../application/backend/services/indexing_service.py) | MySQL-to-ChromaDB upsert, rebuild, and status tracking |
| [`application/backend/services/rag_service.py`](../../application/backend/services/rag_service.py) | Threshold retrieval, diversity selection, context/citation builder |
| [`application/backend/services/groq_service.py`](../../application/backend/services/groq_service.py) | Groq SDK inference (`openai/gpt-oss-120b`) and error mapping |

## 20. Limitations and Future Considerations

- **No OCR**: Image-only/scanned PDFs without extractable text cannot be ingested.
- **Fixed Character Chunking**: Uses character length (`1,000`/`150`) rather than semantic/markdown-header splitting.
- **No Hybrid BM25 / Reranker**: Retrieval relies solely on dense cosine similarity over `all-MiniLM-L6-v2`.
- **No Fine-Tuning or External Orchestration Frameworks**: Uses pre-trained embeddings and direct Groq SDK calls without LangChain or LangGraph.
