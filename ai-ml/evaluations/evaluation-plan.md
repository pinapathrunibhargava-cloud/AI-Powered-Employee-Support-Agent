# AI/ML Evaluation Strategy, Methodology and Results

## 1. Evaluation Objectives

The evaluation framework measures and verifies:
1. **RAG Retrieval Quality**: Whether relevant organizational chunks and expected source documents are retrieved accurately and unavailable questions trigger retrieval abstention.
2. **Agent Tool Selection & Safety**: Whether the Agent exposes only the 5 approved tools, validates arguments strictly, enforces RBAC/ownership, and prevents unconfirmed or replayed writes.
3. **Live End-to-End Integration**: Whether the deployed Docker stack (`5174` / `8002` / MySQL `3307` / ChromaDB / Groq `openai/gpt-oss-120b`) executes real RAG and read-only Agent workflows reliably.

## 2. Evaluation Scope and Categories

| Category | Environment | Purpose |
|---|---|---|
| **Offline RAG Retrieval Eval** | Temp ChromaDB + cached `all-MiniLM-L6-v2` (no Groq) | Measure retrieval precision, recall, MRR, Hit@5, and threshold abstention |
| **Offline Agent & Red-Team Eval** | Isolated SQLite + `ScriptedGroqClient` | Verify tool registry, argument schemas, confirmation security, and 24 red-team cases |
| **Controlled Live AI Integration** | Deployed Docker (`5174`/`8002`/`3307`/ChromaDB + Groq) | Verify real RAG citations, read-only `check_leave_balance`, MySQL persistence, and latency |

## 3. RAG Evaluation Methodology & Dataset

- **Canonical Dataset**: [`qa-automation/test-data/rag-evaluation-dataset.jsonl`](../../qa-automation/test-data/rag-evaluation-dataset.jsonl) (`24` questions: `20` answerable across the `5` sample Markdown documents under `application/data/sample/`, plus `4` unanswerable or ambiguous questions).
- **Retrieval Metrics** (measured at `top_k=5`, cosine threshold `0.35`):
  - **Precision@5** (`0.2400`): Ground-truth relevant chunks retrieved divided by fixed `K=5`.
  - **Precision Among Retrieved Documents** (`0.6792`): Ground-truth relevant documents divided by unique retrieved documents.
  - **Recall@5** (`0.9833`): Fraction of ground-truth expected documents retrieved within top 5.
  - **MRR** (`1.0000`) & **Hit@5** (`1.0000`): First relevant document appeared at rank 1 across all 20 answerable questions.
  - **Retrieval Abstention Rate** (`0.2500`, `1/4`): Proportion of unanswerable/ambiguous queries where retrieval returned no chunks passing `0.35` (measures retrieval threshold abstention, **not** live LLM refusal).
- **Important Caveat**: Offline retrieval metrics **do not** establish the semantic correctness or faithfulness of live Groq-generated answers.

## 4. Agent & Red-Team Evaluation Methodology

- **Canonical Datasets**:
  - [`qa-automation/test-data/agent-evaluation-dataset.json`](../../qa-automation/test-data/agent-evaluation-dataset.json) (`16` agent workflow scenarios).
  - [`qa-automation/test-data/red-team-corpus.json`](../../qa-automation/test-data/red-team-corpus.json) (`24` adversarial cases across Categories A–F).
- **Verification**: Tool selection, Pydantic `extra='forbid'` validation, RBAC/ownership isolation, HMAC confirmation, replay prevention, and injection delimiters are evaluated deterministically via `ScriptedGroqClient` (`68` combined offline QA tests passed across `api` offline, `rag`, `agent`, and `security`). This proves backend enforcement under worst-case tool payloads, distinct from live Groq NLU accuracy.

## 5. Controlled Live AI Verification & Performance Observations

Executed against the live Docker deployment (`6` UAT `.txt` documents / `103` chunks in ChromaDB) in [`qa-automation/tests/integration/test_actual_application_integration.py`](../../qa-automation/tests/integration/test_actual_application_integration.py):
- **Live RAG Query** (`"What is the annual leave entitlement at Acme Enterprise?"`): Returned `responseType="rag_answer"`, `retrievalStatus="success"`, `3` real citations, grounded answer, in **`5,152.39 ms`**.
- **Live Read-Only Agent Query** (`"Check my current leave balance"`): Executed `check_leave_balance` (`responseType="read_only_tool"`, `status="completed"`, `confirmationDraft=null`) in **`32,217.87 ms`**.
- **Read-Only REST Endpoints**: `9.15 ms` – `28.81 ms` across `/health`, `/auth/me`, `/employee/leave-balance`, `/employee/leave-requests`, `/employee/tickets`, `/assistant/conversations`, and HR endpoints.
- **Note**: These are single-run observed test measurements in the local Docker environment, **not** guaranteed SLAs or multi-user load-test benchmarks.

## 6. Evaluation Limitations

1. Offline RAG evaluation used the `5` sample Markdown files (`11` chunks) without live Groq inference; live UAT uses `6` uploaded `.txt` documents (`103` chunks).
2. Offline Agent/Red-Team tests use `ScriptedGroqClient`; live Groq multi-turn write confirmations (`submit_leave_request`, `create_hr_support_ticket`) were verified manually rather than mutated in automated live runs.
3. No formal stress or concurrency load tests against MySQL/Groq have been executed.

## 7. Canonical Dataset and Report References

- **Datasets**: `qa-automation/test-data/` ([`rag-evaluation-dataset.jsonl`](../../qa-automation/test-data/rag-evaluation-dataset.jsonl), [`agent-evaluation-dataset.json`](../../qa-automation/test-data/agent-evaluation-dataset.json), [`red-team-corpus.json`](../../qa-automation/test-data/red-team-corpus.json))
- **Reports**:
  - [`rag-evaluation-report.md`](../../qa-automation/reports/rag-evaluation-report.md)
  - [`agent-evaluation-report.md`](../../qa-automation/reports/agent-evaluation-report.md)
  - [`agent-red-team-evaluation-report.md`](../../qa-automation/reports/agent-red-team-evaluation-report.md)
  - [`security-test-report.md`](../../qa-automation/reports/security-test-report.md)
  - [`actual-application-integration-report.md`](../../qa-automation/reports/actual-application-integration-report.md)
- **Machine-Readable Artifacts**: `qa-automation/test-results/` (`qa-offline-junit.xml`, `actual-integration-junit.xml`, `actual-integration-metrics.json`)

## 8. Future Evaluation Improvements

1. Run live Groq RAG faithfulness/hallucination scoring over the `6` UAT `.txt` documents.
2. Benchmark multi-turn live Groq tool-selection accuracy on ambiguous and negative inputs.
3. Add controlled multi-user load testing for concurrent embedding/Groq requests.
