# Model Card — AI-Powered Employee Support Agent

**Project**: AI-Powered Employee Support Agent
**Scope**: Runtime AI models configured in `application/backend/core/config.py`

---

## 1. Overview

The application uses **two pre-trained AI models** without any custom model training, weight modification, or domain fine-tuning:

1. **Large Language Model (LLM)**: `openai/gpt-oss-120b` hosted via **Groq**.
2. **Sentence Embedding Model**: `sentence-transformers/all-MiniLM-L6-v2` running **locally on CPU**.

---

## 2. Primary Language Model (`openai/gpt-oss-120b` via Groq)

| Attribute | Configured Value / Detail | Source Reference |
|---|---|---|
| **Model Identifier** | `openai/gpt-oss-120b` (`GROQ_MODEL`) | `application/backend/core/config.py` |
| **Inference Provider** | Groq Cloud API (`groq>=0.13.0` Python SDK) | `application/backend/services/groq_service.py` |
| **Temperature** | `0.2` (`GROQ_TEMPERATURE`) | `application/backend/core/config.py` |
| **Request Timeout** | `30.0` seconds (`GROQ_TIMEOUT_SECONDS`) | `application/backend/core/config.py` |
| **Tool Calling Mode** | Native Groq function/tool calling with `parallel_tool_calls=False`, max `3` iterations | `agent_service.py`, `groq_service.py` |
| **Intended Purpose** | Grounded policy/knowledge Q&A from `[SOURCE]` excerpts and controlled 5-tool Agent orchestration | `ai-ml/rag/rag-design.md`, `ai-ml/agent/agent-design.md` |

### Intended Use & Limitations
- **Intended Use**: Answering employee policy, onboarding, IT support, and workflow questions grounded in HR-uploaded documents, and routing self-service requests to the five authorized backend tools.
- **Out-of-Scope / Prohibited Use**: Direct SQL generation, HR leave approval/rejection, HR ticket resolution, role/balance mutation, or open-ended external web tasks.
- **Evaluation Evidence & Caveats**:
  - Offline Agent and Red-Team tests (`68` combined offline QA tests) use `ScriptedGroqClient` and validate deterministic backend enforcement rather than live model NLU accuracy.
  - Controlled live verification in `qa-automation/reports/actual-application-integration-report.md` confirmed grounded RAG citation output (`~5.15s`) and read-only `check_leave_balance` invocation (`~32.22s`).
  - No formal semantic faithfulness benchmark across all domains or production-grade multi-user load validation has been conducted.

---

## 3. Embedding Model (`sentence-transformers/all-MiniLM-L6-v2`)

| Attribute | Configured Value / Detail | Source Reference |
|---|---|---|
| **Model Identifier** | `sentence-transformers/all-MiniLM-L6-v2` (`EMBEDDING_MODEL`) | `application/backend/core/config.py` |
| **Runtime Device** | Local CPU (`EMBEDDING_DEVICE=cpu`) | `application/backend/services/embedding_service.py` |
| **Output Vector Dimension** | `384` dimensions | `EmbeddingService.get_embedding_dimension()` |
| **Normalization** | `normalize_embeddings=True` (L2-normalized for cosine similarity) | `application/backend/services/embedding_service.py` |
| **Model Caching** | Pre-downloaded in Docker image (`HF_HOME=/app/model_cache`); cached in-process via `_MODEL_CACHE` | `application/backend/Dockerfile`, `embedding_service.py` |
| **Vector Store Integration** | Stored in persistent ChromaDB collection `employee_support_knowledge` (`hnsw:space=cosine`) | `application/backend/services/vector_store_service.py` |

### Intended Use & Limitations
- **Intended Use**: Dense semantic encoding of `1,000`-character (`150`-overlap) knowledge chunks and employee queries.
- **Limitations**: English-centric general-purpose sentence encoder; relies purely on dense cosine similarity without hybrid keyword/BM25 search or cross-encoder reranking.
- **Evaluation Evidence**: Offline retrieval evaluation across `24` questions (`qa-automation/reports/rag-evaluation-report.md`) measured `Precision@5 = 0.2400`, `Precision Among Retrieved = 0.6792`, `Recall@5 = 0.9833`, `MRR = 1.0000`, `Hit@5 = 1.0000`, and `Retrieval Abstention = 0.2500 (1/4)`.

---

## 4. Training, Fine-Tuning, and Governance Statement

- **No Custom Training**: Neither model was trained or fine-tuned on organizational or employee data.
- **No Production Claim**: Model configurations are validated for an academic capstone prototype and should not be represented as production-hardened enterprise SLAs.

## 5. Related References

- [RAG Architecture](../ai-ml/rag/rag-design.md)
- [Embeddings Overview](../ai-ml/embeddings/README.md)
- [AI/ML Evaluation Plan](../ai-ml/evaluations/evaluation-plan.md)
- [RAG Evaluation Report](../qa-automation/reports/rag-evaluation-report.md)
- [Actual Deployed Integration Report](../qa-automation/reports/actual-application-integration-report.md)
