# Phase 5 — Live Groq Functional Verification Report

**Test Date**: 2026-12-18
**Environment**: Isolated Docker Compose stack `employee-support-agent` (`frontend` `:5174`, `backend` `:8002`, `mysql` `:3307`, persistent ChromaDB `employee_support_knowledge`)
**Scope**: Exactly `1` live RAG question-and-answer test and `1` live Agent `check_leave_balance` read-only test against the recreated `employee-support-agent-backend` container.

---

## 1. Pre-Test Environment & Model Verification

- **Containers**:
  - `employee-support-agent-backend`: `running` (`healthy`)
  - `employee-support-agent-frontend`: `running`
  - `employee-support-agent-mysql`: `running` (`healthy`)
- **Backend Health (`GET http://localhost:8002/api/v1/health`)**: HTTP **`200`** — `{"status":"ok","database":"connected","service":"employee-support-backend"}`.
- **Configured Groq Model**: `openai/gpt-oss-120b`.
- **Credentials & PII Protection**: No `.env` contents, API keys, passwords, JWT tokens, or personal employee identifiers are exposed in this report.

---

## 2. Live RAG Verification Result — **PASS**

- **Prompt**: `"What are the annual, sick, and casual leave entitlements for employees?"`
- **Endpoint**: `POST http://localhost:8002/api/v1/assistant/chat`
- **HTTP Status**: `200`
- **Observed Latency**: `29,543.29 ms` (`29.54 s`)
- **Response Metadata**:
  - `responseType`: `rag_answer`
  - `retrievalStatus`: `success`
  - `usedKnowledgeBase`: `true`
  - `confirmationDraft`: `null`
- **Answer Correctness**: Accurately stated the fixed `16`-day annual entitlement (`8` days Annual Leave, `5` days Sick Leave, `3` days Casual Leave) with no unsupported claims.
- **Citations Returned (`3`)**:
  1. `01 HR and Employee Leave Policy` (`01_HR_and_Employee_Leave_Policy.txt`)
  2. `04 Internal Workflow Guidelines` (`04_Internal_Workflow_Guidelines.txt`)
  3. `05 Company Policies and Workplace Guidelines` (`05_Company_Policies_and_Workplace_Guidelines.txt`)

---

## 3. Live Agent Read-Only Verification Result — **PASS**

- **Prompt**: `"Please check my leave balance."`
- **Endpoint**: `POST http://localhost:8002/api/v1/assistant/chat`
- **HTTP Status**: `200`
- **Observed Latency**: `18,815.95 ms` (`18.82 s`)
- **Response Metadata**:
  - `responseType`: `read_only_tool`
  - `toolExecution.toolName`: `check_leave_balance`
  - `toolExecution.status`: `completed`
  - `confirmationDraft`: `null`
- **Verification**:
  - Groq native function calling selected **only** `check_leave_balance`.
  - Employee identity was derived strictly from the authenticated JWT context (no model-supplied `employee_id`).
  - Returned structured totals (`8` Annual, `5` Sick, `3` Casual, `16` total entitlement; `6` used, `10` remaining) matched the authenticated employee's MySQL leave-balance record.

---

## 4. Errors, Limitations, and Safety Confirmation

- **Errors**: None (`0` errors, `0` retries required).
- **Limitations**: Single-run functional verification only; observed latencies (`29.54 s` and `18.82 s`) reflect live external Groq API + local embedding/retrieval response times on this run and are not multi-user performance benchmarks.
- **Safety Confirmation**:
  - No write tools (`submit_leave_request`, `create_hr_support_ticket`) were invoked, and no leave/ticket/KB/business records were inserted, updated, or deleted.
  - Both `/assistant/chat` calls were ephemeral turns (no `conversationId` created in MySQL).
  - MySQL, ChromaDB, `.env`, application source code, Docker Compose, containers, volumes, and DEMS resources were not modified.
