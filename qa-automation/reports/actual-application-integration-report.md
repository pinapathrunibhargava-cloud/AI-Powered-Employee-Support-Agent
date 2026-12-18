# Actual Deployed-Application Integration Report

**Execution Date**: 2026-12-17
**Target Stack**: Frontend Nginx (`http://localhost:5174`), FastAPI Backend (`http://localhost:8002`), MySQL 8.4 (`localhost:3307`), Persistent ChromaDB (`employee_support_knowledge`), Groq API (`openai/gpt-oss-120b`).
**Suite**: `qa-automation/tests/integration/test_actual_application_integration.py` + `qa-automation/tests/api/test_api_live.py`
**Result**: **6 passed, 0 failed** in `40.56s` (`qa-automation/test-results/actual-integration-junit.xml`).

---

## 1. End-to-End Infrastructure & Data Integrity Checks

- **Frontend Root (`http://localhost:5174/`)**: HTTP `200`, `4.45 ms`.
- **Frontend -> Backend Proxy (`http://localhost:5174/api/v1/health`)**: HTTP `200` (`{"status": "ok"}`), `6.78 ms`.
- **MySQL 8.4 + ChromaDB State**:
  - `6` knowledge-base documents present (`6` `Indexed`), `103` total chunks persisted.
  - Preserved ticket `TKT-2026-7D54A9` verified intact in `GET /api/v1/hr/tickets`.
  - Predefined 16-day leave entitlement (`8` Annual + `5` Sick + `3` Casual) verified from MySQL.

---

## 2. Controlled Read-Only Live AI Verification

To avoid mutating production records while verifying true end-to-end RAG + Agent execution:
1. Created a temporary conversation via `POST /api/v1/assistant/conversations` through Nginx (`5174`).
2. **Live RAG Query** (`"What is the annual leave entitlement at Acme Enterprise?"`):
   - `responseType`: `rag_answer`, `usedKnowledgeBase`: `true`, `retrievalStatus`: `success`
   - Returned `3` real ChromaDB source citations and grounded answer (`8` / `16` days).
   - End-to-end latency: **`5,152.39 ms`**.
3. **Live Read-Only Agent Query** (`"Check my current leave balance"`):
   - `responseType`: `read_only_tool`, `toolExecution.toolName`: `check_leave_balance`, `toolExecution.status`: `completed`, `confirmationDraft`: `null`.
   - End-to-end latency: **`32,217.87 ms`**.
4. **MySQL Conversation Persistence & Cleanup**:
   - Verified `GET /api/v1/assistant/conversations/{id}` returned all `4` messages (`2` user + `2` assistant) in **`14.62 ms`**.
   - Deleted the temporary test conversation via `DELETE /api/v1/assistant/conversations/{id}` in `finally` cleanup.

---

## 3. Read-Only API Latency Benchmarks (`http://localhost:8002`)

| Endpoint | Status | Observed Latency (ms) |
|---|---|---:|
| `GET /api/v1/health` | `200` | `12.31` |
| `GET /api/v1/auth/me` | `200` | `17.83` |
| `GET /api/v1/employee/leave-balance` | `200` | `26.82` |
| `GET /api/v1/employee/leave-requests` | `200` | `28.81` |
| `GET /api/v1/employee/tickets` | `200` | `16.79` |
| `GET /api/v1/assistant/conversations` | `200` | `14.32` |
| `GET /api/v1/hr/knowledge-base/documents` (via `5174` proxy) | `200` | `11.30` |
| `GET /api/v1/hr/tickets` (via `5174` proxy) | `200` | `9.15` |
