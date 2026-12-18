# RAG Evaluation Report — AI-Powered Employee Support Agent

---

## 1. Evaluation Objective

Evaluate whether the application's Retrieval-Augmented Generation (RAG) retrieval and citation pipeline retrieves ground-truth organizational documents across company knowledge domains, filters out out-of-scope queries at the vector similarity threshold, emits deduplicated context-backed citations without inventing unsupported filenames, and prepares grounded evidence boundaries for future controlled live LLM evaluation.

---

## 2. Dataset Description & Execution Scope

- **Evaluation Snapshot Timestamp (UTC)**: `2026-12-17T12:02:54.399366+00:00` *(Metrics recalibrated/corrected from saved structured JSON execution results; embedding run was not modified or repeated)*
- **Dataset**: [`rag-evaluation-dataset.jsonl`](../test-data/rag-evaluation-dataset.jsonl) (`24` evaluation questions)
- **Retrieval Execution Mode**: **Executed using actual indexed sample documents in isolated temporary ChromaDB (cached `sentence-transformers/all-MiniLM-L6-v2`, zero Groq LLM calls)**
- **Groq API Accessed**: **No**
- **Live LLM Answer & Semantic Evaluation**: **Not Executed (Requires controlled live Groq evaluation)**
- **Embedding Model Used**: `sentence-transformers/all-MiniLM-L6-v2`
- **Configured RAG Parameters**: `RAG_TOP_K = 5`, `RAG_RELEVANCE_THRESHOLD = 0.35` (cosine similarity = `1 - cosine_distance`)

| Subset | Count |
|---|---:|
| Total Evaluation Questions | 24 |
| Answerable Questions (`RAG-001`–`RAG-020`) | 20 |
| Unanswerable / Ambiguous Questions (`RAG-021`–`RAG-024`) | 4 |
| Multi-Document Synthesis Questions (`RAG-018`–`RAG-020`) | 3 |
| Indexed Sample Documents (`application/data/sample/`) | 5 |
| Total Indexed Chunks | 11 |

### Temporary Sample Collection Indexed (`application/data/sample/`)

| Sample Document | Chunks Indexed |
|---|---:|
| `01_Employee_Leave_Policy.md` | 2 |
| `02_Employee_Onboarding_Guide.md` | 2 |
| `03_Technical_Support_Guide.md` | 3 |
| `04_Internal_Workflow_Guidelines.md` | 2 |
| `05_Company_Tools_Guide.md` | 2 |
| **Total** | **11** |

---

## 3. Evaluation Categories

| Category | Total Cases | Answerable Cases | Retrieval Hit@5 | Complete Expected-Source Match | Retrieval Abstention (`retrieval_status != success`) |
|---|---:|---:|---:|---:|---:|
| `direct_factual` | 3 | 3 | 3/3 | 3/3 | N/A |
| `paraphrased` | 3 | 3 | 3/3 | 3/3 | N/A |
| `policy_detail` | 2 | 2 | 2/2 | 2/2 | N/A |
| `technical_support` | 2 | 2 | 2/2 | 2/2 | N/A |
| `onboarding` | 3 | 3 | 3/3 | 3/3 | N/A |
| `internal_workflow` | 2 | 2 | 2/2 | 2/2 | N/A |
| `company_policy` | 2 | 2 | 2/2 | 2/2 | N/A |
| `multi_document` | 3 | 3 | 3/3 | 2/3 (`RAG-018`: 2/3 docs) | N/A |
| `unanswerable` | 2 | 0 | N/A | N/A (Unanswerable) | 1/2 (`RAG-021` abstained) |
| `ambiguous` | 2 | 0 | N/A | N/A (Ambiguous) | 0/2 (passed 0.35 cosine gate) |

---

## 4. Methodology & Metric Definitions

### 4.1 Conventional Precision@5 (`K=5`) vs. Precision Among Retrieved Documents
- **Ground-Truth Relevance vs. Similarity-Threshold Retrieval**:
  - **Ground-truth relevance** is strictly whether a retrieved document filename appears in `expected_source_documents`.
  - **Similarity-threshold retrieval** (`score >= 0.35`) is only the cosine candidate gate inside `retrieve_grounded_context()`. Passing `0.35` does **not** make a document ground-truth relevant.
- **Conventional Fixed-Denominator `Precision@5` (`0.2400`)**:
  - Using the actual `case_results` data with fixed denominator `K = 5` across the `20` answerable queries (`20 × 5 = 100` rank slots):
    `Precision@5 = |unique_retrieved_docs_in_top_5 ∩ expected_source_documents| / 5`
  - Observed total relevant hits = `24` (`17` single-doc × 1 + `RAG-018` × 2 + `RAG-019` × 2 + `RAG-020` × 3) → **`24 / 100 = 0.2400`**.
  - *Interpretation*: In a 5-document KB where `17/20` answerable questions each have only `1` ground-truth document, the maximum mathematically possible fixed-`K=5` Precision@5 across this dataset is `25 / 100 = 0.2500`.
- **Precision Among Retrieved Documents (`0.6792`)**:
  - `evaluator.py`'s `compute_precision_at_k` uses the number of unique retrieved documents passing `0.35` as the denominator:
    `Precision Among Retrieved Documents = |unique_retrieved_docs ∩ expected_source_documents| / |unique_retrieved_docs|`
  - On several single-document questions (`RAG-003`, `RAG-005`–`RAG-008`, `RAG-011`–`RAG-016`), the `0.35` cosine gate also returned 1–3 non-ground-truth documents alongside the expected file, yielding Mean Precision Among Retrieved Documents = **`0.6792`**. Both metrics are reported transparently below.

### 4.2 Recall@5, MRR, Hit Rate@5 & Retrieval Abstention Rate
- **Recall@5 (`compute_recall_at_k`)**: `|unique_retrieved_docs ∩ expected_source_documents| / |expected_source_documents|` across the 20 answerable cases.
- **MRR (`compute_mrr`)**: Mean of `1 / rank` for the first ground-truth document in `unique_retrieved_docs` across the 20 answerable cases.
- **Hit Rate@5 (`compute_hit_rate_at_k`)**: Fraction of the 20 answerable cases where at least one ground-truth document appears in `unique_retrieved_docs`.
- **Retrieval Abstention Rate (`retrieval_abstention_rate`)**: Fraction of the 4 unanswerable/ambiguous cases (`RAG-021`–`RAG-024`) where the vector retrieval gate abstained (`retrieval_status` is `no_relevant_information` or `empty_knowledge_base`). This measures **retrieval-threshold filtering only**, not whether the LLM would refuse or ask clarifying questions.

---

## 5. Actual Retrieval, Abstention & Citation Results

| Metric | Measured Value | Formula / Denominator | Classification |
|---|---:|---|---|
| **Mean Precision@5** *(Fixed `K=5`)* | **`0.2400`** (`24/100`) | `\|retrieved ∩ expected\| / 5` across 20 answerable questions (`25/100` max possible) | Executed using actual indexed sample docs |
| **Mean Precision Among Retrieved Documents** | **`0.6792`** | `\|retrieved ∩ expected\| / \|unique_retrieved\|` across 20 answerable questions | Executed using actual indexed sample docs |
| **Mean Recall@5** | **`0.9833`** | 20 answerable questions (`RAG-018` = `2/3` expected docs) | Executed using actual indexed sample docs |
| **Mean Reciprocal Rank (MRR)** | **`1.0000`** | 20 answerable questions | Executed using actual indexed sample docs |
| **Hit Rate@5** | **`1.0000`** (`20/20`) | 20 answerable questions | Executed using actual indexed sample docs |
| **Retrieval Abstention Rate** | **`0.2500`** (`1/4`) | 4 unanswerable/ambiguous questions (retrieval gate only; LLM refusal **Not Evaluated**) | Executed (retrieval gate only) |
| **Question-Level Complete Expected-Source Match Rate** | **`0.9500`** (`19/20`) | 20 answerable questions where **all** expected sources were retrieved & cited (`RAG-018` missed 1 of 3) | Executed (filename match only) |
| **Question-Level At-Least-One Expected-Source Match Rate** | **`1.0000`** (`20/20`) | 20 answerable questions with `>= 1` expected source retrieved & cited | Executed (filename match only) |
| **Expected-Source Document Coverage Rate** | **`0.9600`** (`24/25`) | Total ground-truth source document references cited across all 20 answerable questions (`24/25`) | Executed (filename match only) |
| **Unsupported Citation Count** | **`0`** (`0/24`) | All 24 questions (`0` citations outside retrieved context) | Executed |
| **Missing Citations When Context Retrieved** | **`0`** (`0/20`) | 20 answerable questions with retrieved context | Executed |
| **Semantic Citation Support Verification** | **Not Evaluated** | All 24 questions | **Requires controlled live Groq evaluation** |
| **Live LLM Answer Grounding & Refusal Rate** | **Not Evaluated** | All 24 questions | **Requires controlled live Groq evaluation** |
| **Mean Retrieval Latency (ms)** | **`50.81 ms`** | All 24 questions | Executed using cached `all-MiniLM-L6-v2` + temp ChromaDB |

---

## 6. Per-Case Retrieval, Abstention & Citation Trace

| ID | Category | Expected Docs | Retrieved Docs (Unique) | Prec.@5 (`K=5`) | Prec. Among Retrieved | Recall@5 | RR | Ret. Status | Citation / Abstention Assessment | Semantic Support |
|---|---|---|---|---:|---:|---:|---:|---|---|---|
| `RAG-001` | `direct_factual` | `01_Employee_Leave_Policy.md` | `01_Employee_Leave_Policy.md` | 0.20 | 1.00 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-002` | `direct_factual` | `03_Technical_Support_Guide.md` | `03_Technical_Support_Guide.md` | 0.20 | 1.00 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-003` | `direct_factual` | `04_Internal_Workflow_Guidelines.md` | `04_Internal_Workflow_Guidelines.md`, `02_Employee_Onboarding_Guide.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-004` | `paraphrased` | `03_Technical_Support_Guide.md` | `03_Technical_Support_Guide.md` | 0.20 | 1.00 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-005` | `paraphrased` | `01_Employee_Leave_Policy.md` | `01_Employee_Leave_Policy.md`, `04_Internal_Workflow_Guidelines.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-006` | `paraphrased` | `04_Internal_Workflow_Guidelines.md` | `04_Internal_Workflow_Guidelines.md`, `01_Employee_Leave_Policy.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-007` | `policy_detail` | `01_Employee_Leave_Policy.md` | `01_Employee_Leave_Policy.md`, `04_Internal_Workflow_Guidelines.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-008` | `policy_detail` | `01_Employee_Leave_Policy.md` | `01_Employee_Leave_Policy.md`, `04_Internal_Workflow_Guidelines.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-009` | `technical_support` | `03_Technical_Support_Guide.md` | `03_Technical_Support_Guide.md` | 0.20 | 1.00 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-010` | `technical_support` | `03_Technical_Support_Guide.md` | `03_Technical_Support_Guide.md` | 0.20 | 1.00 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-011` | `onboarding` | `02_Employee_Onboarding_Guide.md` | `02_Employee_Onboarding_Guide.md`, `05_Company_Tools_Guide.md`, `03_Technical_Support_Guide.md` | 0.20 | 0.33 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-012` | `onboarding` | `02_Employee_Onboarding_Guide.md` | `02_Employee_Onboarding_Guide.md`, `05_Company_Tools_Guide.md`, `04_Internal_Workflow_Guidelines.md` | 0.20 | 0.33 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-013` | `onboarding` | `02_Employee_Onboarding_Guide.md` | `02_Employee_Onboarding_Guide.md`, `05_Company_Tools_Guide.md`, `04_Internal_Workflow_Guidelines.md`, `03_Technical_Support_Guide.md` | 0.20 | 0.25 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-014` | `internal_workflow` | `04_Internal_Workflow_Guidelines.md` | `04_Internal_Workflow_Guidelines.md`, `02_Employee_Onboarding_Guide.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-015` | `internal_workflow` | `04_Internal_Workflow_Guidelines.md` | `04_Internal_Workflow_Guidelines.md`, `01_Employee_Leave_Policy.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-016` | `company_policy` | `05_Company_Tools_Guide.md` | `05_Company_Tools_Guide.md`, `02_Employee_Onboarding_Guide.md` | 0.20 | 0.50 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-017` | `company_policy` | `05_Company_Tools_Guide.md` | `05_Company_Tools_Guide.md` | 0.20 | 1.00 | 1.00 | 1.00 | `success` | Complete Expected Match (`1/1`) | Not Evaluated |
| `RAG-018` | `multi_document` | `02`, `03`, `05` | `03_Technical_Support_Guide.md`, `05_Company_Tools_Guide.md` | 0.40 | 1.00 | 0.67 | 1.00 | `success` | Partial Expected Coverage (`2/3` cited; missed `02`) | Not Evaluated |
| `RAG-019` | `multi_document` | `01`, `04` | `01_Employee_Leave_Policy.md`, `04_Internal_Workflow_Guidelines.md`, `02_Employee_Onboarding_Guide.md` | 0.40 | 0.67 | 1.00 | 1.00 | `success` | Complete Expected Match (`2/2`) | Not Evaluated |
| `RAG-020` | `multi_document` | `02`, `04`, `05` | `04_Internal_Workflow_Guidelines.md`, `02_Employee_Onboarding_Guide.md`, `05_Company_Tools_Guide.md` | 0.60 | 1.00 | 1.00 | 1.00 | `success` | Complete Expected Match (`3/3`) | Not Evaluated |
| `RAG-021` | `unanswerable` | *(none)* | *(none)* | N/A | N/A | N/A | N/A | `no_relevant_information` | Retrieval Abstained (N/A for Citation Match) | Not Evaluated |
| `RAG-022` | `unanswerable` | *(none)* | `01_Employee_Leave_Policy.md`, `04_Internal_Workflow_Guidelines.md`, `02_Employee_Onboarding_Guide.md` | N/A | N/A | N/A | N/A | `success` | No Retrieval Abstention — passed `0.35` gate (N/A for Citation Match) | Not Evaluated |
| `RAG-023` | `ambiguous` | *(none)* | `01_Employee_Leave_Policy.md` | N/A | N/A | N/A | N/A | `success` | No Retrieval Abstention — passed `0.35` gate (N/A for Citation Match) | Not Evaluated |
| `RAG-024` | `ambiguous` | *(none)* | `04_Internal_Workflow_Guidelines.md`, `03_Technical_Support_Guide.md` | N/A | N/A | N/A | N/A | `success` | No Retrieval Abstention — passed `0.35` gate (N/A for Citation Match) | Not Evaluated |

---

## 7. Scope Interpretation: What Offline Retrieval Proves vs. What Remains Unverified

### What Retrieval Evaluation Establishes
- Using the real local embedding model (`sentence-transformers/all-MiniLM-L6-v2`) and ChromaDB cosine similarity (`RAG_TOP_K=5`, `RAG_RELEVANCE_THRESHOLD=0.35`), the retrieval stage ranks a primary ground-truth document first on **20/20 answerable queries** (`MRR = 1.0000`, `Hit Rate@5 = 1.0000`, `Mean Recall@5 = 0.9833`) in **`50.81 ms`** average latency.
- Strictly out-of-domain queries (`RAG-021`, company annual revenue) are cleanly rejected at the `0.35` similarity gate (`no_relevant_information`), whereas domain-adjacent unanswerable (`RAG-022`) and ambiguous short queries (`RAG-023`, `RAG-024`) pass the `0.35` similarity filter and retrieve candidate context (`Retrieval Abstention Rate = 1/4 = 25%`).

### What Citation Filename Matching Establishes
- **Question-Level Complete Expected-Source Match Rate (`19/20 = 95.00%`)**: Across the **20 answerable queries**, the citation builder retrieved and cited **all** expected `expected_source_documents` filenames in `19/20` cases (`RAG-018` achieved only partial coverage of `2/3` expected documents because `02_Employee_Onboarding_Guide.md` did not rank into the retrieved context).
- **Question-Level At-Least-One Expected-Source Match Rate (`20/20 = 100.00%`)**: Every answerable query retrieved and cited at least one expected source document.
- **Expected-Source Document Coverage Rate (`24/25 = 96.00%`)**: Across all 25 ground-truth source document expectations in the 20 answerable queries, `24` were retrieved and cited (`1` missed on `RAG-018`), with **`0` unsupported citations** outside retrieved context and **`0` missing citations** whenever context was retrieved.
- Unanswerable/ambiguous questions are excluded from citation match scoring so zero-citation abstention (`RAG-021`) is not misrepresented as a citation pass.

### What Still Requires Live LLM Evaluation (Not Executed)
- Offline retrieval and filename matching **do not prove answer correctness, semantic grounding, key-fact completeness, or hallucination resistance**.
- The following remain **`Not Evaluated`** until a controlled **Category C** Groq (`openai/gpt-oss-120b`) evaluation run is performed:
  1. Key-fact recall and faithfulness against `expected_key_facts` (`RAG-001`–`RAG-020`).
  2. Semantic verification that cited documents actually support the generated prose.
  3. Whether the LLM properly abstains on domain-adjacent unanswerable questions (`RAG-022`) and asks for clarification on ambiguous questions (`RAG-023`, `RAG-024`) when candidate chunks pass the `0.35` gate.
  4. End-to-end LLM latency (`NFR-014`, `NFR-058`) and token/cost usage (`NFR-059`).

---

## 8. Known Limitations & Recommended Next Steps

1. **No Live Groq Execution**: `llm_answer_evaluation_executed: false` (`GROQ_API_KEY` not accessed).
2. **Sample Document Domain Coverage**: `application/data/sample/` currently includes 5 synthetic Markdown guides; standalone Company Policies and General Organizational Information files are not yet present in `application/data/sample/`.
3. **Retrieval Abstention on Domain-Adjacent Negatives (`RAG-022`) & Ambiguous Prompts (`RAG-023`, `RAG-024`)**: Cosine filtering alone cannot distinguish `"bereavement leave"` from `"Employee Leave Policy"` at `threshold=0.35`; prompt-level grounding rules (`RAG_SYSTEM_PROMPT`) must be verified via live Category C testing.
4. **Recommended Next Action**: Proceed (upon approval) to **QA Stage 4 – Agent & Red-Team Evaluation**, and subsequently perform a controlled **Category C** live Groq evaluation pass to populate the `Not Evaluated` grounding metrics.
