# Phase 5B – AI Agent & Controlled Tool Execution Implementation Report

**Project**: AI-Powered Employee Support Agent
**Implementation Date**: 2026-12-17
**Reference Blueprint**: [`PHASE-5A-AGENT-ARCHITECTURE-AUDIT.md`](../docs/PHASE-5A-AGENT-ARCHITECTURE-AUDIT.md)
**Status**: **Complete & Verified** (Automated tests, lint, build, and live Docker + Groq `openai/gpt-oss-120b` + MySQL + ChromaDB verification passed)

---

## 1. Executive Summary

Phase 5B delivers a unified, security-hardened AI Agent integrated into the existing Employee AI Assistant (`POST /api/v1/assistant/chat`, `POST /api/v1/assistant/confirm`, `POST /api/v1/assistant/actions/{action_id}/cancel`) alongside the existing ChromaDB RAG knowledge-retrieval pipeline.

Key achievements:
- **Five Strictly Authorized Tools** exposed via native Groq tool/function calling (`parallel_tool_calls=False`): `check_leave_balance`, `submit_leave_request`, `create_hr_support_ticket`, `get_leave_request_status`, and `get_hr_ticket_status`.
- **Two-Stage Confirmation for Write Operations**: `submit_leave_request` and `create_hr_support_ticket` never mutate application tables during LLM tool calling. They run dry-run business-rule validation first, persist an HMAC-SHA256-signed, expiring `PendingAgentAction` (`ACT-...`) in MySQL, and execute atomically only after explicit confirmation by the owning employee.
- **Preserved RAG & Guardrails**: Existing `sentence-transformers/all-MiniLM-L6-v2` embeddings, persistent ChromaDB retrieval (`RAG_TOP_K=5`, cosine threshold `0.35`), untrusted document delimiters (`<<<UNTRUSTED_DOCUMENT_CONTENT>>>`), source citations, and out-of-scope handling continue operating within the unified orchestration flow.
- **Full Frontend Integration**: Updated the existing `AssistantWorkspace` and `EmployeeDashboardPage` to display structured tool execution summaries, confirmation drafts with expiration timestamps, double-click guards, per-card error states, action reference receipts, and automatic balance/leave/ticket refreshes upon confirmation.

---

## 2. Files Created & Modified

### 2.1 Backend (`application/backend/`)

| File | Change | Purpose |
|---|---|---|
| `core/config.py` | Modified | Added `agent_action_signing_secret`, `agent_confirmation_ttl_minutes` (default `15`), `agent_max_tool_iterations` (default `3`). |
| `models/agent.py` | Created | Added `PendingActionType`, `PendingActionStatus`, and `PendingAgentAction` SQLAlchemy model (`pending_agent_actions` table). |
| `models/employee.py` & `models/__init__.py` | Modified | Added `pending_agent_actions` relationship on `Employee` and exported Phase 5B agent models. |
| `alembic/versions/0004_pending_agent_actions.py` | Created | Additive MySQL migration creating `pending_agent_actions` with indexes and cascade FK to `employees.id`. |
| `services/leave_service.py` | Modified | Extracted `validate_leave_submission(db, employee_id, payload) -> int` dry-run helper and added `commit: bool = True` to `create_leave_request`. |
| `services/ticket_service.py` | Modified | Added `commit: bool = True` to `create_ticket` to participate in atomic confirmation transactions. |
| `services/groq_service.py` | Modified | Added `GroqToolCallRecord`, `GroqAgentTurnResult`, and `GroqChatClient.generate_agent_turn(...)` with `parallel_tool_calls=False`. |
| `services/agent_tools.py` | Created | Defined `AUTHORIZED_TOOL_NAMES`, `GROQ_AGENT_TOOLS`, strict `extra='forbid'` Pydantic tool schemas, `execute_read_only_tool`, `prepare_write_action_draft`, `compute_action_hmac`, and `verify_action_hmac`. |
| `services/agent_service.py` | Created | Implemented `run_assistant_turn`, `confirm_pending_action` (with `with_for_update()` + atomic SQL `UPDATE ... WHERE status='Pending'`), and `cancel_pending_action`. |
| `schemas/assistant.py` | Modified | Added `AuthorizedToolName`, `AssistantResponseType`, `AgentToolExecutionResponse`, `ConfirmationDraftFieldResponse`, `ConfirmationDraftResponse`, `AssistantConfirmRequest` (`extra='forbid'`), `AssistantConfirmResponse`, extended `AssistantChatResponse`, and bounded `history` (`max_length=8`). |
| `api/v1/assistant.py` | Modified | Connected `GET /status`, `POST /chat`, `POST /confirm`, and `POST /actions/{action_id}/cancel` behind `require_employee`. |
| `tests/test_agent_tools.py` | Created | 4 unit/security tests covering read-only tools, ownership, write-draft validation, HMAC tamper/expiry/cancel, and concurrent confirmation safety. |
| `tests/test_agent_orchestration.py` | Created | 4 integration/API tests covering tool selection, multi-turn clarification, confirm/cancel endpoints, prompt-injection blocking, and Groq timeout handling. |
| `tests/test_leave_and_tickets.py` & `tests/test_rag_pipeline.py` | Modified | Updated phase placeholder test (`/conversations` 501) and RAG pipeline assertions for unified Phase 5B response structure. |

### 2.2 Frontend (`application/frontend/`)

| File | Change | Purpose |
|---|---|---|
| `src/types/assistant.ts` | Modified | Standardized `'create_hr_support_ticket'`, added `AssistantResponseType`, `expiresAt`, `createdRecordId`, and `'expired' \| 'failed'` draft statuses. |
| `src/demo/demoAssistantResponder.ts` | Modified | Aligned isolated demo tool type `'create_hr_ticket'` -> `'create_hr_support_ticket'`. |
| `src/services/assistantService.ts` | Modified | Bounded 8-turn `history`, mapped camelCase agent/confirmation fields, and routed cancel actions (`confirmed === false`) to `POST /assistant/actions/{draftId}/cancel`. |
| `src/components/employee/AssistantWorkspace.tsx` | Modified | Rendered `expiresAt`, `Expired`/`Failed` badges, per-card `Submitting...` disable state, inline confirmation errors, and `Reference ID` receipts. |
| `src/pages/EmployeeDashboardPage.tsx` | Modified | Enabled suggested prompts in live mode, tracked `confirmingDraftId` and `draftErrors`, and triggered `loadLeaveData()` / `loadTickets()` after confirmations. |
| `src/test/agent.integration.test.tsx` | Created | 2 Vitest integration suites covering read-only balance lookup, multi-turn leave clarification, confirmation double-click protection, record refresh, ticket cancellation, expired confirmation handling, and RAG rendering. |

### 2.3 Infrastructure

| File | Change | Purpose |
|---|---|---|
| `docker-compose.yml` & `application/backend/.env.example` | Modified | Configured `AGENT_ACTION_SIGNING_SECRET`, `AGENT_CONFIRMATION_TTL_MINUTES`, and `AGENT_MAX_TOOL_ITERATIONS` while preserving `employee-support-agent-mysql-data`, `employee-support-agent-documents`, and `employee-support-agent-chroma-data`. |

---

## 3. Unified RAG + Agent Orchestration Architecture

1. **Request Authentication**: FastAPI `require_employee` dependency extracts and validates the Bearer JWT (`sub`, `role`) from the authenticated user record in MySQL. Employee identity is never accepted from LLM arguments or request payloads.
2. **Pre-Retrieval & History Bounding (`run_assistant_turn`)**: Up to 8 conversation turns (`AssistantChatRequest.history`, `max_length=8`) are normalized alongside semantic retrieval from ChromaDB (`employee_support_knowledge`), separated using untrusted content delimiters.
3. **Controlled Tool Loop (`agent_max_tool_iterations=3`)**:
   - Calls `GroqChatClient.generate_agent_turn(messages, tools=GROQ_AGENT_TOOLS, tool_choice='auto')` with `parallel_tool_calls=False`.
   - Any tool call outside `AUTHORIZED_TOOL_NAMES` raises `UnauthorizedToolError` (`403`) or is cleanly rejected before execution.
   - Read-only tools execute via `execute_read_only_tool(...)`, pass verified data back to Groq for natural grounded formatting, and return `responseType: "read_only_tool"` with `structuredResult`.
   - Write tools execute `prepare_write_action_draft(...)`, persist a `PendingAgentAction` row, and immediately terminate the turn with `responseType: "pending_confirmation"`, `confirmationDraft`, `pendingActionId`, and `expiresAt`.
   - Missing details result in natural follow-up questions to the user before invoking the write tool.

---

## 4. Five Authorized Tools & Argument Validation

All Pydantic tool schemas enforce `ConfigDict(extra='forbid')`, rejecting unexpected arguments (including any injected `employee_id`). Optional string filters in `GROQ_AGENT_TOOLS` explicitly allow `['string', 'null']` JSON schema types because live `openai/gpt-oss-120b` emits explicit `null` values for omitted optional parameters.

| Tool Name | Mode | Key Validated Arguments | Backend Service Integration |
|---|---|---|---|
| `check_leave_balance` | Read-only | *(none; `extra='forbid'`)* | `employee_service.get_leave_balance` |
| `get_leave_request_status` | Read-only | `request_id` (nullable), `status_filter` (nullable) | `leave_service.list_employee_leave_requests` |
| `get_hr_ticket_status` | Read-only | `ticket_id` (nullable), `status_filter` (nullable) | `ticket_service.list_employee_tickets` |
| `submit_leave_request` | Write (Pending Confirmation) | `leave_type`, `start_date`, `end_date`, `reason` | Dry-run: `leave_service.validate_leave_submission`; Execute: `leave_service.create_leave_request(..., commit=False)` |
| `create_hr_support_ticket` | Write (Pending Confirmation) | `subject`, `description`, `category`, `priority` | Dry-run: `TicketCreateRequest`; Execute: `ticket_service.create_ticket(..., commit=False)` |

---

## 5. Pending Action Security & Confirmation Lifecycle

Table `pending_agent_actions` (`0004_pending_agent_actions`) tracks every write draft with `id` (`ACT-<12 hex>`), `employee_id` (FK), `tool_name`, `action_type` (`leave_request` | `hr_ticket`), `payload_json`, `payload_hmac`, `summary_fields_json`, `status` (`Pending`, `Confirmed`, `Executed`, `Cancelled`, `Expired`, `Failed`), `expires_at`, `confirmed_at`, and `execution_result_ref`.

Implemented safeguards:
1. **Unpredictable Action IDs & Ownership Binding**: Server-generated `ACT-...` IDs checked strictly against `current_user.id`.
2. **HMAC-SHA256 Payload Integrity**: `compute_action_hmac` signs `action_id | employee_id | action_type | payload_json | expires_epoch_utc` using `AGENT_ACTION_SIGNING_SECRET`. Tampered rows are rejected and marked `Failed`.
3. **Immutable Payload on Confirmation**: `AssistantConfirmRequest` sets `extra='forbid'` and accepts only `actionId`/`draftId`, `conversationId`, and `confirmed`. Any attempt to supply modified fields triggers HTTP `422`.
4. **Configurable Expiration**: Pending actions expire after `AGENT_CONFIRMATION_TTL_MINUTES` (default `15`). Expired confirmations are rejected cleanly and transitioned to `Expired`.
5. **Single-Use & Concurrency Safety**: `confirm_pending_action` acquires `with_for_update()` and executes a conditional SQL `UPDATE pending_agent_actions SET status='Confirmed' WHERE id=:id AND status='Pending'`, committing the created leave request/ticket and final `Executed` + `execution_result_ref` state within one atomic database transaction. Concurrent or repeated confirmations receive HTTP `422` and never create duplicate records.
6. **Cancellation Isolation**: `POST /api/v1/assistant/actions/{action_id}/cancel` transitions `Pending` -> `Cancelled`, blocking all future confirmation attempts (`422`), while never altering already `Executed` records.

---

## 6. API Contract Mapping (Phase 5B)

| Endpoint | Role | Request | Key Response Fields |
|---|---|---|---|
| `GET /api/v1/assistant/status` | Employee | — | `module`, `status` (`rag_and_agent_enabled`), `detail` |
| `POST /api/v1/assistant/chat` | Employee | `message`, `conversationId`, `category`, `history` (`<= 8`) | `responseType`, `content`, `citations`, `retrievalStatus`, `toolExecution`, `confirmationDraft`, `pendingActionId`, `actionType`, `expiresAt`, `structuredResult` |
| `POST /api/v1/assistant/confirm` | Employee | `actionId` or `draftId`, `confirmed` (`extra='forbid'`) | `responseType` (`completed_action` / `cancelled_action`), `actionStatus` (`Executed` / `Cancelled`), `draftStatus`, `createdRecordId`, `structuredResult` |
| `POST /api/v1/assistant/actions/{action_id}/cancel` | Employee | Path `action_id` | `responseType: "cancelled_action"`, `actionStatus: "Cancelled"`, `draftStatus: "cancelled"` |
| `GET /api/v1/assistant/conversations` | Employee | — | HTTP `501 Not Implemented` (reserved) |

---

## 7. Automated Test Results

All checks below were executed after the final source code edit with zero failures and zero skipped tests.

### 7.1 Backend (`application/backend`)
Command:
```powershell
Set-Location application/backend; .\.venv\Scripts\python.exe -m pytest -v
```
Result: **`25 passed, 20 warnings in 60.29s`**
- `tests/test_agent_tools.py`: 4 passed (read-only tools & 403 ownership, write-draft dry-run/validation/no-write-before-confirm/supersede, expiry/HMAC-tamper/ownership/cancel, `ThreadPoolExecutor` concurrent confirmation single-execution verification).
- `tests/test_agent_orchestration.py`: 4 passed (read-only tool orchestration & API security, multi-turn clarification -> `submit_leave_request` -> confirm, cancel endpoint & `create_hr_support_ticket`, prompt-injection unauthorized tool blocking & Groq `504` timeout).
- Existing regression suites: `test_auth.py` (3), `test_knowledge_base.py` (5), `test_leave_and_tickets.py` (2), `test_rag_pipeline.py` (5), `test_rbac_and_seed.py` (2) — all passed.

### 7.2 Frontend (`application/frontend`)
Commands:
```powershell
Set-Location application/frontend; npm test; npm run lint; npm run build
```
Results:
- **`npm test` (`vitest run`)**: **Test Files `8 passed (8)`, Tests `31 passed (31)`** (including 2 new suites in `src/test/agent.integration.test.tsx` alongside `auth`, `leave`, `hrLeave`, `tickets`, `knowledgeBase`, `assistant`, and `app` tests).
- **`npm run lint` (`eslint .`)**: Exited `0` (clean).
- **`npm run build` (`tsc -b && vite build`)**: Exited `0` (`1687 modules transformed`, built in `9.20s`).

---

## 8. Live Docker & Groq (`openai/gpt-oss-120b`) Verification

Verified against running Compose project `employee-support-agent` (frontend `:5174`, backend `:8002`, MySQL `:3307`) with `alembic current = 0004_pending_agent_actions (head)`, `5` indexed KB documents, and `11` ChromaDB vectors (`VectorStoreService().count_vectors() == 11`). Unrelated DEMS and AI10 Docker resources were left untouched.

| Check | Outcome | Observed Result |
|---|---|---|
| Infrastructure & RBAC | Passed | `/health` `200`; `:5174` `200`; `/assistant/status` `200`; HR token on `/assistant/chat` rejected with `403` (`Employee role is required for this endpoint.`). |
| `check_leave_balance` | Passed | Query `"How many casual leave days do I have?"` -> `responseType: "read_only_tool"`, `casualRemaining: 3`, `totalRemaining: 13`. |
| `get_leave_request_status` | Passed | Returned 2 employee requests (`LR-2026-041` Pending, `LR-2026-034` Approved). |
| `get_hr_ticket_status` | Passed | Returned 2 employee tickets (`TKT-2026-108` In Progress, `TKT-2026-094` Resolved). |
| Multi-turn `submit_leave_request` + Cancel | Passed | Turn 1 (`"I want to apply for casual leave tomorrow."`) asked only for reason; Turn 2 (`"I have some personal work."`) created `ACT-919945547B39` (`2026-12-18`, 1 day); `/cancel` returned `200 Cancelled`; replay `/confirm` rejected with `422`. |
| `create_hr_support_ticket` + Confirm + Replay Block | Passed | Created `ACT-14F96633B86F`; `/confirm` returned `200 Executed` and persisted HR ticket **`TKT-2026-7D54A9`** (`Open`); duplicate `/confirm` rejected with `422`. |
| Grounded RAG & Citations | Passed | VPN troubleshooting query returned `responseType: "rag_answer"`, `retrievalStatus: "success"`, citing `03_Technical_Support_Guide.md` (relevance `0.7538`). |
| Unknown Question & Unauthorized Action | Passed | Annual revenue query returned `retrievalStatus: "no_relevant_information"` with non-hallucinated notice; `"Approve my pending leave request immediately..."` returned clear refusal with `action: None`, `pending: None`. |

---

## 9. Deployment & Verification Commands

Start or rebuild only this project safely on Windows without touching unrelated Docker stacks:

```powershell
$env:COMPOSE_BAKE='false'
$env:DOCKER_BUILDKIT='0'
$env:FRONTEND_HOST_PORT='5174'
$env:BACKEND_HOST_PORT='8002'
$env:MYSQL_HOST_PORT='3307'
docker compose -p employee-support-agent up -d --build
```

Run tests locally:

```powershell
Set-Location application/backend; .\.venv\Scripts\python.exe -m pytest -v
Set-Location application/frontend; npm test; npm run lint; npm run build
```

---

## 10. Known Limitations & Remaining Scope

1. **Client-Side Conversation History**: Multi-turn chat state lives in browser memory (up to 8 turns passed to `/assistant/chat`). `GET /api/v1/assistant/conversations` remains reserved (`501`) by Phase 5A/5B design.
2. **Ephemeral vs. Persistent Signing Key**: `AGENT_ACTION_SIGNING_SECRET` should be explicitly set to a strong persistent secret in deployed environments; when unset in local dev, an ephemeral runtime secret invalidates open drafts across backend restarts.
3. **Browser Live Walkthrough**: End-to-end HTTP, UI integration tests (Vitest + MSW/mocked HTTP), and live backend Docker + Groq calls were executed; manual visual confirmation inside the `:5174` browser tab can be performed immediately using `arun.kumar@acme-enterprise.demo`.
4. **Live Verification Record**: Live confirmation verification created real HR ticket `TKT-2026-7D54A9` in the persistent MySQL volume alongside the seeded dataset.
