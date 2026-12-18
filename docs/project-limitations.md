# Project Limitations — AI-Powered Employee Support Agent

**Project**: AI-Powered Employee Support Agent (Academic Capstone Prototype)
**Purpose**: Accurate technical, operational, and testing scope limitations based on implemented code and executed QA/UAT records.

---

## 1. Document Ingestion & RAG Limitations

- **Supported Formats Only**: Supports `.pdf`, `.docx`, `.txt`, and `.md` up to `15 MB` (`kb_max_file_size_mb=15`).
- **No OCR for Scanned PDFs**: Image-only/scanned PDFs without extractable text cannot be parsed and raise `DocumentProcessingError`.
- **Fixed Character Chunking**: Splits text by fixed character count (`1,000` chars, `150` overlap) rather than semantic or Markdown-heading boundaries.
- **Dense-Only Retrieval**: Uses `sentence-transformers/all-MiniLM-L6-v2` (`384`-d) cosine similarity (`top_k=5`, `rag_relevance_threshold=0.35`) without hybrid BM25/keyword search or reranking.
- **No Page Numbers for TXT/MD**: Only PDF extractions populate `page_start` / `page_end`; plain-text and Markdown citations omit page numbers.

## 2. LLM & AI Agent Scope Limitations

- **External Groq Dependency**: Inference and native tool calling depend on Groq API availability, rate limits, and network latency using `openai/gpt-oss-120b` (`groq_timeout_seconds=30.0`).
- **Closed Five-Tool Scope**: Only `check_leave_balance`, `get_leave_request_status`, `get_hr_ticket_status`, `submit_leave_request`, and `create_hr_support_ticket` are exposed.
- **Write Confirmation & Expiry**: Write tools stage `PendingAgentAction` records expiring after `15` minutes (`agent_confirmation_ttl_minutes=15`) and require explicit user confirmation; unconfirmed drafts expire without mutating business tables.
- **Prohibited Capabilities**:
  - The Agent cannot approve/reject leave, resolve/close HR tickets, modify balances/roles, or create IT (ITSM) support tickets.
  - **No direct LLM access to MySQL** exists.
  - **No custom model training or fine-tuning** is implemented.
  - **No external LangChain/LangGraph or external tracing platform** (LangSmith/OTel) is used.

## 3. Enterprise Integration & Infrastructure Limitations

- **Synthetic Capstone Scope**: Uses predefined demonstration employees and uploaded sample/UAT documents—no live enterprise HRMS, payroll, SSO/LDAP, or email notification integration exists.
- **No Multi-User Load or Stress Testing**: No formal concurrency/load benchmarks have been run against MySQL or Groq.
- **Single-Run Latency Observations**: Controlled live integration checks (`qa-automation/reports/actual-application-integration-report.md`) observed `~5.15s` (`5,152.39 ms`) for live RAG and `~32.22s` (`32,217.87 ms`) for a live read-only Agent turn (`check_leave_balance`). These are isolated single-run test measurements, not formal performance benchmarks or SLAs.

## 4. Testing and UAT Scope Limitations

- **Automated QA vs. Manual UAT**:
  - **Automated QA (`166 passed, 0 failed`)** covers offline unit/API/RAG/Agent/security tests, isolated Playwright, and controlled live read-only integration/Playwright checks.
  - **Manual UAT (`business-analysis/07-backlog-and-uat/uat-results.md`)**: Out of `48` documented scenarios, **`26` Passed**, **`0` Failed**, **`0` Blocked**, and **`22` remain `Not Run`** (particularly negative/error scenarios, manual HR leave approval/rejection, and manual adversarial/security scenarios).
- **Prototype Status**: The system is verified as an integrated capstone prototype ready for demonstration and remaining manual sign-off, not as a production-hardened enterprise deployment.

## 5. Related References

- [RAG Design](../ai-ml/rag/rag-design.md) & [Agent Design](../ai-ml/agent/agent-design.md)
- [AI/ML Evaluation Plan](../ai-ml/evaluations/evaluation-plan.md)
- [Release Readiness Report](../qa-automation/reports/release-readiness-report.md)
- [UAT Results](../business-analysis/07-backlog-and-uat/uat-results.md)
