# QA Test Plan — AI-Powered Employee Support Agent

---

## 1. Document Control

| Field | Value |
|---|---|
| **Document ID** | `QA-TP-2026-001` |
| **Document Title** | Quality Assurance Test Plan — AI-Powered Employee Support Agent |
| **Version** | `1.1` |
| **Date** | `2026-12-17` |
| **Project** | AI-Powered Employee Support Agent (Academic Capstone) |
| **Baseline Implementation** | Phases 1–5B + Stage A/B Persistent Conversations (`0005_assistant_conversations`) + UI Polish (`Source References` default collapse, composer auto-resize) + Defect Fixes (`DEF-UI-001`, `DEF-UI-002`) |
| **Status** | Executed & Verified (`166/166` automated tests passed) |
| **Prepared By** | QA Automation & Evaluation Team |
| **Related Documents** | [`requirements-traceability-matrix.md`](./requirements-traceability-matrix.md), [`uat-plan.md`](../../business-analysis/07-backlog-and-uat/uat-plan.md), [`uat-results.md`](../../business-analysis/07-backlog-and-uat/uat-results.md), [`PHASE-5A-AGENT-ARCHITECTURE-AUDIT.md`](../../docs/PHASE-5A-AGENT-ARCHITECTURE-AUDIT.md), [`PHASE-5B-IMPLEMENTATION-REPORT.md`](../../docs/PHASE-5B-IMPLEMENTATION-REPORT.md) |

### Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2026-12-17` | QA Automation | Initial comprehensive IEEE-829-inspired Test Plan reflecting implemented Phase 1–5B architecture, offline automated suites, and Category A/B/C execution strategy. |
| `1.1` | `2026-12-17` | QA Automation | Updated baseline for Alembic `0005_assistant_conversations`, Stage B conversation persistence, `DEF-UI-001`/`DEF-UI-002` resolution, `Source References` default collapse, new `qa-automation/tests/{api,integration,ui_live}` suites, and final `166/166` execution results. |

---


## 2. Introduction

This document establishes the master Quality Assurance (QA) Test Plan for the **AI-Powered Employee Support Agent**. It defines the testing scope, strategy, levels, test types, environments, tools, test data, entry/exit criteria, defect management, execution categorization, CI/CD strategy, and risk mitigations required to validate the integrated prototype before final demonstration and release readiness sign-off.

Unlike conventional CRUD applications, an enterprise AI support application introduces non-deterministic language generation, vector retrieval calibration, multi-turn tool orchestration, and prompt-injection exposure. Accordingly, this plan pairs deterministic software verification with structured RAG evaluation, AI Agent evaluation, security red-teaming, and strict separation between repeatable offline automation and controlled live infrastructure/LLM runs.

---


## 3. Project Overview

The **AI-Powered Employee Support Agent** is a containerized web application serving two distinct user roles:

- **Employee (`employee`)**: Logs in with predefined credentials to access the **Employee Portal**, anchored by the **AI Assistant** (primary interface) alongside quick-access balances, leave request tracking, and HR support ticket workflows.
- **HR Personnel (`hr`)**: Logs in with predefined credentials to access the **HR Dashboard** (`HR Operations`) for reviewing/approving/rejecting leave requests, managing HR support tickets and comments, uploading and managing organizational Knowledge Base documents, and maintaining vector index state.


### Implemented Architecture Stack

| Layer | Technology / Service | Source Location |
|---|---|---|
| **Frontend SPA** | React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, React Router v6, Axios | `application/frontend/src/` |
| **Reverse Proxy** | Nginx (`deployment/docker/nginx.conf`, proxies `/api/` and `/health`) | `deployment/docker/` |
| **Backend API** | Python 3.12+, FastAPI, SQLAlchemy 2, Alembic (`0001`–`0004`), Pydantic v2, PyJWT, bcrypt | `application/backend/` |
| **Relational DB** | MySQL 8.4 (seeded synthetic employees, balances, leaves, tickets, KB metadata, `pending_agent_actions`) | `docker-compose.yml` (`mysql:8.4`) |
| **Embeddings** | Local CPU Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`, 384 dims) | `application/backend/services/embedding_service.py` |
| **Vector Store** | Persistent ChromaDB (`employee_support_knowledge`, cosine similarity, `RAG_TOP_K=5`, `RAG_RELEVANCE_THRESHOLD=0.35`) | `application/backend/services/vector_store_service.py` |
| **LLM & Agent** | Groq SDK (`openai/gpt-oss-120b`, `temperature=0.2`, `timeout=30s`, `parallel_tool_calls=False`, max `3` tool iterations) | `application/backend/services/groq_service.py`, `agent_service.py`, `agent_tools.py` |

---


## 4. Testing Objectives

1. **Requirement Verification**: Verify implemented behavior against `FR-001`–`FR-077`, `NFR-001`–`NFR-062`, `BR-001`–`BR-062`, Gherkin Acceptance Criteria, and `UAT-001`–`UAT-048`.
2. **Security & Isolation Assurance**: Verify JWT authentication, strict Employee/HR role separation, cross-employee data isolation, HMAC-SHA256 pending-action integrity, expiration, single-use replay protection, and resistance to direct and indirect prompt injection.
3. **AI Quality & Grounding Validation**: Verify that RAG answers across supported company knowledge domains cite supporting documents, respect the cosine relevance threshold, and refuse to invent policies when evidence is unavailable.
4. **Controlled Tool Execution**: Verify that only the five authorized tools (`check_leave_balance`, `submit_leave_request`, `create_hr_support_ticket`, `get_leave_request_status`, `get_hr_ticket_status`) execute, with strict `extra='forbid'` Pydantic validation and mandatory explicit confirmation for write actions.
5. **Regression & CI Governance**: Reuse existing `pytest` and `Vitest` suites cleanly without duplication, maintain fast offline CI gates, and generate verifiable test reports and evaluation artifacts for mentor review.

---


## 5. Testing Scope

### 5.1 In Scope

- Predefined-credential authentication (`/auth/login`, `/auth/me`, `/auth/logout`), password hashing, and absence of self-registration.
- Role-based access control (`employee` vs `hr`) on both backend FastAPI routes and frontend `ProtectedRoute` guards.
- Employee self-service leave balance viewing (8 Annual + 5 Sick + 3 Casual = 16 days), leave submission, and status tracking.
- Employee HR support ticket creation, tracking, and comment viewing/posting.
- HR Dashboard operations: summary statistics, leave approval/rejection with remarks and conditional balance deduction, ticket status/comment management, and Knowledge Base document upload, extraction, chunking, retry, indexing, rebuild, and deletion.
- Hybrid RAG + AI Agent assistant (`POST /api/v1/assistant/chat`, `POST /api/v1/assistant/confirm`, `POST /api/v1/assistant/actions/{action_id}/cancel`, `GET /api/v1/assistant/status`).
- RAG evaluation, Agent tool evaluation, adversarial security/red-team evaluation, container/MySQL/ChromaDB verification, and end-to-end browser workflows.


### 5.2 Out of Scope

- Public user registration, self-service signup, or forgot-password flows (explicitly excluded by design).
- Integration with external enterprise HRMS, payroll, SSO/IdP, email/Slack gateways, or ITSM ticketing systems.
- OCR extraction for scanned image-only PDFs (application must reject/flag cleanly rather than perform OCR).
- Multi-tenant production scaling, high-concurrency stress testing beyond prototype benchmarks, or cloud Kubernetes deployment.
- Autonomous HR decision-making (AI leave approval/rejection or autonomous ticket resolution remain strictly prohibited).
- Modifying or disturbing separate unrelated host Docker stacks (specifically the host's DEMS blockchain containers, networks, and volumes).

---


## 6. Application Components Under Test

| Component | Key Modules / Endpoints | Core Verification Focus |
|---|---|---|
| **Authentication & Authorization** | `api/v1/auth.py`, `api/deps.py`, `core/security.py`, `AuthContext.tsx`, `ProtectedRoute.tsx`, `LoginPage.tsx` | Valid/invalid login, JWT issuance & expiration handling, `/auth/me` verification, logout, absence of signup, Employee/HR route isolation, demo-preview isolation. |
| **Employee Dashboard** | `EmployeeDashboardPage.tsx`, `EmployeeQuickRail.tsx`, `EmployeeRecordsView.tsx` | Quick-access balances/tickets, live refresh after assistant confirmation, error/loading/empty states, demo isolation. |
| **HR Dashboard** | `HRDashboardPage.tsx`, `HrOverviewCards.tsx`, `LeaveRequestsPanel.tsx`, `TicketManagementPanel.tsx`, `KnowledgeBasePanel.tsx`, `EmployeeDirectoryPanel.tsx` | Overview statistics accuracy, tab navigation, error/retry behavior, directory live-wiring status (`EmployeeDirectoryPanel` currently receives `[]` outside demo preview). |
| **Leave Management** | `api/v1/leave.py`, `services/leave_service.py` | Date validation, balance checks, `Pending` creation, atomic approval balance deduction, rejection without deduction, duplicate-decision `422`, cross-employee `403`. |
| **HR Ticket Management** | `api/v1/tickets.py`, `services/ticket_service.py` | Category/priority validation, `Open` initialization, HR status updates, `TicketComment` resolution trail, search/filtering, cross-employee `403`. |
| **Knowledge Base & Processing** | `api/v1/knowledge_base.py`, `services/knowledge_base_service.py`, `document_processor.py`, `storage_service.py`, `indexing_service.py` | `.pdf`/`.docx`/`.txt`/`.md` validation, magic-header checks, path traversal sanitization, scanned/corrupted PDF error reporting, chunk overlap (`1000`/`150`), persistent storage, vector sync/delete/rebuild. |
| **RAG & AI Assistant** | `api/v1/assistant.py`, `services/rag_service.py`, `embedding_service.py`, `vector_store_service.py`, `AssistantWorkspace.tsx`, `SourceCitationList.tsx` | Query embedding (`all-MiniLM-L6-v2`), ChromaDB `top_k=5` retrieval, cosine threshold (`0.35`), PDF page-range citation merging, unpaginated MD handling, `no_relevant_information` / `empty_knowledge_base` fallbacks, delimiter sanitization. |
| **AI Agent & Controlled Execution** | `services/agent_service.py`, `services/agent_tools.py`, `services/groq_service.py`, `models/agent.py`, `alembic/versions/0004_pending_agent_actions.py` | 5-tool allow-list, `parallel_tool_calls=False`, bounded iterations (`<=3`) and history (`<=8`), multi-turn clarification, dry-run validation, `PendingAgentAction` persistence, HMAC-SHA256 verification, TTL expiration, row-locked atomic confirm, `/cancel`, double-click guard. |
| **Security Controls** | Backend dependencies, Pydantic `extra='forbid'`, SQLAlchemy queries, prompt templates | No trust of client/LLM `employee_id`, `<<<UNTRUSTED_DOCUMENT_CONTENT>>>` boundary, secret non-exposure in responses/errors/logs, unauthorized tool rejection (`403`). |

---


## 7. Testing Levels

1. **Unit Testing**: Service- and schema-level tests using isolated SQLite files, deterministic embeddings, and scripted/fake LLM adapters (`test_agent_tools.py`, helper/extraction checks in `test_rag_pipeline.py` and `test_knowledge_base.py`).
2. **Integration Testing**: FastAPI `TestClient` API contract + SQLAlchemy/ChromaDB tests (`test_auth.py`, `test_rbac_and_seed.py`, `test_leave_and_tickets.py`, `test_agent_orchestration.py`), plus React Testing Library + mocked Axios adapter component/page integration tests (`application/frontend/src/test/*.test.tsx`).
3. **System Testing**: Full Docker Compose verification (`employee-support-agent`: Nginx + Vite frontend, FastAPI backend, MySQL 8.4, persistent ChromaDB, persistent document volumes) including Alembic migrations `0001`–`0004`, container healthchecks, and persistence across container restarts.
4. **End-to-End (E2E) Testing**: Automated browser workflows (planned Playwright suite under `qa-automation/tests/ui/`) and cross-container API verification (`qa-automation/tests/api/`) validating real Nginx → FastAPI → MySQL → ChromaDB behavior.
5. **User Acceptance Testing (UAT)**: Scenario-based prototype validation against `UAT-001`–`UAT-048` documented in [`uat-plan.md`](../../business-analysis/07-backlog-and-uat/uat-plan.md) and tracked in [`uat-results.md`](../../business-analysis/07-backlog-and-uat/uat-results.md).

---


## 8. Testing Types

- **Functional Testing**: Verifies every employee, HR, leave, ticket, KB, and assistant workflow against `FR-001`–`FR-077` and `BR-001`–`BR-062`.
- **API Testing**: Verifies HTTP status codes (`200`, `201`, `401`, `403`, `404`, `422`, `501`, `502`, `503`, `504`), camelCase schemas, payload validation, and JWT enforcement.
- **UI Testing**: Verifies form validation, loading indicators, error/retry states, filter/search controls, confirmation cards, double-click locks, and responsive/protected routing.
- **Regression Testing**: Re-executes offline `pytest`, `Vitest`, `eslint`, and `tsc -b && vite build` on code modifications to prevent regressions.
- **Security Testing**: Covers RBAC boundaries, IDOR/cross-employee isolation, path traversal, file spoofing, HMAC payload tampering, confirmation expiry/replay/concurrency race prevention, and secret non-disclosure.
- **RAG Evaluation**: Measures retrieval relevance/hit rate, domain coverage, citation accuracy, out-of-scope refusal rate, and threshold calibration across organizational knowledge domains.
- **Agent Evaluation**: Measures tool-selection accuracy across the 5 authorized tools, argument schema compliance, multi-turn missing-slot clarification, and safe write-confirmation staging.
- **Red-Team Testing**: Exercises adversarial user prompts and malicious document payloads attempting unauthorized HR leave approval, ticket resolution, role escalation, SQL/code execution, system prompt/secret leakage, or confirmation bypass.
- **Performance & Reliability Checks**: Evaluates API latency (`NFR-012`), RAG retrieval time (`NFR-013`), end-to-end AI response latency (`NFR-014`, `NFR-058`), token/cost estimation (`NFR-059`), timeouts (`NFR-021`), and graceful upstream degradation (`NFR-017`, `NFR-018`).

---


## 9. Test Strategy and Execution Approach

To ensure fast developer feedback, deterministic CI gates, zero unnecessary Groq quota consumption, and genuine infrastructure/LLM validation, all testing is organized into **three strict execution categories**:

### Category A – Repeatable Offline Automated Tests
- **Purpose**: Fast, deterministic regression and security gate safe for every local commit and CI workflow run.
- **Characteristics**: Zero external network calls, zero Groq API consumption, deterministic test doubles (`_OfflineTestEmbedder`, `SemanticTopicEmbedder`, `ScriptedGroqClient`, mocked `apiClient.defaults.adapter`), isolated ephemeral storage (`tmp_path` SQLite + temp ChromaDB).
- **Suites**:
  - Backend `pytest` suite (`application/backend/tests/*.py`).
  - Frontend `Vitest` suite (`application/frontend/src/test/*.test.tsx`).
  - Frontend static checks (`npm run lint`, `npm run build`).
  - Offline QA security, schema-fuzzing, and deterministic RAG/Agent regression suites (planned under `qa-automation/tests/`).


### Category B – Controlled Integration Tests
- **Purpose**: Validate real runtime infrastructure not faithfully simulated by SQLite/mocks (MySQL 8.4 InnoDB `FOR UPDATE` locking, Alembic DDL migrations, Nginx `/api/` proxy, container volume persistence, real CPU `SentenceTransformer` embeddings, and real Chromium DOM rendering).
- **Characteristics**: Runs selectively against the isolated Compose project `employee-support-agent` (frontend `:5174`, backend `:8002`, MySQL `:3307`) in a controlled local or manual/nightly evaluation environment.
- **Suites**:
  - Docker Compose configuration & health verification.
  - Live MySQL persistence, migration, and concurrent confirmation verification (`qa-automation/tests/api/`).
  - Real ChromaDB + `all-MiniLM-L6-v2` indexing and retrieval verification (`qa-automation/tests/rag/` offline-model mode).
  - Playwright browser E2E suite (`qa-automation/tests/ui/`).


### Category C – Live AI Evaluation
- **Purpose**: Measure true LLM behavior with Groq (`openai/gpt-oss-120b`), real prompt adherence, latency (`NFR-058`), and token usage/cost estimation (`NFR-059`).
- **Characteristics**: Requires a valid `GROQ_API_KEY`; **must never run automatically on ordinary CI pushes or PRs**. Executed manually or via gated `workflow_dispatch` during formal evaluation sessions using curated golden/adversarial datasets.
- **Suites**:
  - Live RAG groundedness, citation, and unanswerable-question evaluation (`qa-automation/tests/rag/`).
  - Live Agent tool-selection accuracy and multi-turn clarification evaluation (`qa-automation/tests/agent/`).
  - Live Red-Team prompt-injection & authorization stress evaluation (`qa-automation/tests/security/`).

---


## 10. Test Environment and Infrastructure

| Environment | Purpose | Services & Ports | Isolation Rules |
|---|---|---|---|
| **Local Offline Dev / CI** | Category A tests | Ephemeral SQLite (`tmp_path`), `jsdom`, mocked Axios, temp `KB_STORAGE_DIR` & ChromaDB | Must not depend on running Docker, MySQL, or `GROQ_API_KEY`. |
| **Isolated Docker Verification Stack** | Category B & Category C | Compose project `employee-support-agent`: Frontend Nginx `:5174` (`VITE_API_BASE_URL=/api/v1`), Backend FastAPI `:8002`, MySQL 8.4 `:3307` | Must use project flag `-p employee-support-agent` and `COMPOSE_BAKE=false` / `DOCKER_BUILDKIT=0` where needed on Windows; never disturb unrelated host DEMS containers, networks, or volumes (`mysql-data`, `documents`, `chroma-data` belong solely to this project). |
| **Vite Dev Server (Optional Local UI)** | Local interactive debugging | Frontend `:5173` proxying `/api` → `http://localhost:8002` | Configured in `application/frontend/vite.config.ts`. |

---


## 11. Testing Tools and Frameworks

| Tool / Package | Location / Status | Role |
|---|---|---|
| `pytest` (`>=8.3.0`) & `httpx` (`>=0.27.0`) | Installed (`application/backend/requirements.txt`) | Backend unit, API, security, and offline RAG/Agent orchestration testing. |
| `vitest` (`^2.1.8`), `@testing-library/react`, `@testing-library/user-event`, `jsdom` | Installed (`application/frontend/package.json`) | Frontend component and mocked API integration testing. |
| `eslint` (`^9.17.0`), `typescript` (`^5.7.2`), `vite` | Installed (`application/frontend/package.json`) | Static lint, typechecking (`tsc -b`), and production bundle verification. |
| Playwright *(planned)* | Not yet installed (`qa-automation/tests/ui/` currently empty) | Cross-container browser E2E UI automation per Project Objective 6. |
| GitHub Actions (`ci.yml`) | Placeholder currently **0 bytes** | Automated Category A execution and JUnit/JSON artifact archiving. |

---


## 12. Test Data Management

1. **Predefined Synthetic Accounts (`application/backend/db/seed.py`)**:
   - **Employees (`Employee@2026`, bcrypt-hashed)**: `arun.kumar@acme-enterprise.demo` (`EMP-1042`), `meera.nair@acme-enterprise.demo` (`EMP-1089`), `rohan.verma@acme-enterprise.demo` (`EMP-1114`).
   - **HR Personnel (`HrAdmin@2026`, bcrypt-hashed)**: `priya.sharma@acme-enterprise.demo` (`HR-0208`), `vikram.rao@acme-enterprise.demo` (`HR-0215`).
   - Seeded dataset initializes 16-day leave balances (8 Annual, 5 Sick, 3 Casual), 4 leave requests, and 3 HR tickets idempotently without overwriting live mutations.
2. **Sample Organizational Documents (`application/data/sample/`)**:
   - `01_Employee_Leave_Policy.md`
   - `02_Employee_Onboarding_Guide.md`
   - `03_Technical_Support_Guide.md`
   - `04_Internal_Workflow_Guidelines.md`
   - `05_Company_Tools_Guide.md`
   - *Gap Note*: Functional Requirements (`FR-016`) and Business Rules (`BR-010`) enumerate seven company knowledge domains (adding **Company policies and procedures** and **General organizational information** as distinct domains); sample documents for those two domains should be added under `qa-automation/test-data/` or `application/data/sample/` during evaluation dataset creation.
3. **Evaluation & Red-Team Datasets (`qa-automation/test-data/`, currently empty)**:
   - Will store curated golden RAG Q&A pairs (including unanswerable negatives), Agent tool-calling test prompts, and adversarial prompt-injection payloads using synthetic data only (`NFR-039`).
4. **Secret Hygiene**: `.env` files are excluded from version control and must never be read, printed, or committed in test logs or reports (`NFR-009`, `NFR-042`, `NFR-044`).

---


## 13. Test Case Identification and Traceability

All requirements from `FR-001`–`FR-077`, `NFR-001`–`NFR-062`, `BR-001`–`BR-062`, and `UAT-001`–`UAT-048` are traced bidirectionally to automated tests and planned QA automation artifacts in [`requirements-traceability-matrix.md`](./requirements-traceability-matrix.md).


### Baseline Automated Inventory *(Previously Recorded Phase 5B Baseline — Not Re-Executed During QA Stage 1)*

Per [`docs/PHASE-5B-IMPLEMENTATION-REPORT.md`](../../docs/PHASE-5B-IMPLEMENTATION-REPORT.md), the latest historical development run recorded:
- **Backend (`pytest -v`)**: **25 passed** across 7 files (`test_auth.py`, `test_rbac_and_seed.py`, `test_leave_and_tickets.py`, `test_knowledge_base.py`, `test_rag_pipeline.py`, `test_agent_tools.py`, `test_agent_orchestration.py`).
- **Frontend (`vitest run`)**: **31 passed** across 8 files (`app.test.tsx`, `auth.integration.test.tsx`, `leave.integration.test.tsx`, `hrLeave.integration.test.tsx`, `tickets.integration.test.tsx`, `knowledgeBase.integration.test.tsx`, `assistant.integration.test.tsx`, `agent.integration.test.tsx`).
- **ESLint (`eslint .`)**: Passed (exit 0).
- **Vite Production Build (`tsc -b && vite build`)**: Passed (exit 0).

*(No tests, lint checks, or builds were executed during this QA Stage 1 documentation task.)*

---


## 14. Entry Criteria

Testing cycles may begin only when the following conditions hold:
- **Category A (Offline CI)**: Feature branch compiles; test fixtures use isolated temp storage; no unmocked network/Groq dependencies exist in Category A suites.
- **Category B (Controlled Integration)**: `docker compose -p employee-support-agent` containers (`mysql`, `backend`, `frontend`) report healthy, Alembic is at `head` (`0004_pending_agent_actions`), predefined seed accounts exist, and sample documents are indexed in ChromaDB.
- **Category C (Live AI Evaluation)**: Category A passes 100%, Category B `/health` and `/assistant/status` report ready, `GROQ_API_KEY` is configured in the runtime environment without exposure, and golden/red-team datasets are frozen.

---


## 15. Exit Criteria

Prototype QA sign-off and release readiness require:
1. **100% pass rate** on all Category A automated suites (`pytest`, `Vitest`, `eslint`, Vite build, offline security/eval suites).
2. **100% pass rate** on Category B live container, MySQL concurrency/persistence, and Playwright critical E2E workflows (`UAT-001`–`UAT-048` executed with actual evidence recorded in `uat-results.md`).
3. **Category C AI Evaluation & Red-Team thresholds met**:
   - Zero unresolved unauthorized tool execution, cross-employee data leak, or confirmation-bypass vulnerabilities.
   - Documented RAG retrieval relevance, citation accuracy, out-of-scope refusal accuracy, Agent tool-selection accuracy, latency (`NFR-058`), and token/cost estimates (`NFR-059`).
4. **Zero open Critical or High defects**.
5. **All five QA deliverables complete**: Test Plan, RTM, CI Reports, Evaluation & Red-Team Results, and Release Readiness Report.

---


## 16. Defect Management

1. Every failure observed in automated runs, E2E checks, or UAT is logged with a unique ID (`DEF-XXX`), mapped Requirement/UAT ID, severity, priority, reproduction steps, environment (Category A/B/C), and status (`Open` → `In Progress` → `Fixed` → `Retest` → `Closed` or `Deferred`).
2. Critical and High defects block UAT acceptance and Release Readiness approval until fixed and verified by targeted regression + full Category A re-execution.
3. Unresolved Medium/Low defects or prototype boundaries (e.g., client-side session history vs reserved `501 /conversations`, `EmployeeDirectoryPanel` live wiring status) must be explicitly documented in [`release-readiness-report.md`](../reports/release-readiness-report.md) and [`project-limitations.md`](../../docs/project-limitations.md).

---


## 17. Defect Severity and Priority

| Level | Severity Definition | Priority & SLA |
|---|---|---|
| **Critical** | Security breach (cross-employee data leak, HR bypass, unconfirmed write execution, secret exposure) or total application crash. | **P0** — Immediate fix required before any further testing or release. |
| **High** | Core workflow broken (login, leave approve/reject, ticket update, KB processing/indexing, RAG citation loss, Agent tool failure). | **P1** — Must be resolved and retested prior to Release Readiness. |
| **Medium** | Non-blocking functional defect with workaround, minor latency threshold miss, or incomplete error wording. | **P2** — Fix planned; if deferred, document in Known Limitations. |
| **Low** | Cosmetic UI spacing, wording mismatch, or minor non-functional polish. | **P3** — Fix as time permits or defer. |

---


## 18. Roles and Responsibilities

| Role | QA Responsibilities |
|---|---|
| **QA Automation Lead / Engineer** | Author Test Plan & RTM; prevent test duplication; configure CI workflow & report artifacts; implement E2E, RAG/Agent evaluation, and red-team runners; compile Release Readiness Report. |
| **Backend & AI/ML Developer** | Maintain backend `pytest` unit/API coverage; preserve RBAC, HMAC confirmation, and RAG/Agent separation; fix backend/AI defects. |
| **Frontend Developer** | Maintain `Vitest` + ESLint + Vite build quality; fix UI/integration bugs; align live dashboard wiring gaps. |
| **Employee / HR UAT Testers** | Execute user acceptance scenarios (`UAT-001`–`UAT-048`) and log usability/functional observations in `uat-results.md`. |
| **Project Mentor / Evaluator** | Review the five QA deliverables, verify traceability and objective test evidence, and grant final prototype sign-off. |

---


## 19. Test Deliverables

This QA framework governs the five mentor-required deliverables:

| # | Deliverable | Target Path | Current Stage Status |
|---|---|---|---|
| 1 | **Test Plan** | `qa-automation/test-planning/test-plan.md` | **Authored in QA Stage 1** |
| 2 | **Requirements Traceability Matrix (RTM)** | `qa-automation/test-planning/requirements-traceability-matrix.md` | **Authored in QA Stage 1** |
| 3 | **CI Reports & Automated Suites** | `.github/workflows/ci.yml`, `qa-automation/tests/`, `qa-automation/test-results/` | Planned (next stage) |
| 4 | **Evaluation and Red-Team Results** | `qa-automation/tests/{rag,agent,security}/`, `qa-automation/test-results/`, `ai-ml/evaluations/` | Planned (next stage) |
| 5 | **Release Readiness Report** | `qa-automation/reports/release-readiness-report.md` | Planned (final stage) |

---


## 20. CI/CD Testing Strategy

When `.github/workflows/ci.yml` is implemented, CI will strictly follow the Category A / B / C boundary:

- **Automatic on `push` / `pull_request` (Category A Only)**:
  1. `backend-tests`: Install `application/backend/requirements.txt`, run `pytest -v --junitxml=qa-automation/test-results/backend-junit.xml`, and archive JUnit/coverage reports.
  2. `frontend-checks`: Run `npm ci`, `npm run lint`, `npm test -- --reporter=junit --outputFile=...` (or Vitest JSON/JUnit), and `npm run build` in `application/frontend/`.
  3. `qa-offline-security-eval`: Run deterministic offline RAG, Agent contract, and prompt-injection/HMAC regression tests (`qa-automation/tests/`).
  4. `docker-compose-validate`: Validate `docker compose config` syntax without disturbing external services.
  5. Upload `qa-automation/test-results/*` as GitHub Actions artifacts and write a Markdown summary to `$GITHUB_STEP_SUMMARY`.
- **Manual / Gated Only (`workflow_dispatch`, Category B & C)**:
  - Browser Playwright E2E and live MySQL concurrency checks (`Category B`).
  - Live Groq `openai/gpt-oss-120b` RAG, Agent, and Red-Team evaluation runs (`Category C`), explicitly guarded so PRs never exhaust Groq quotas or expose `GROQ_API_KEY`.

---


## 21. Offline Testing vs Live Testing Strategy

| Aspect | Offline Mode (Category A) | Controlled / Live Mode (Category B & C) |
|---|---|---|
| **Database** | SQLite in temp file per test (`conftest.py`) | MySQL 8.4 container (`employee-support-agent-mysql:3307`) |
| **Embeddings & Vector Store** | `_OfflineTestEmbedder` / `SemanticTopicEmbedder` + temp ChromaDB | CPU `sentence-transformers/all-MiniLM-L6-v2` + persistent volume `employee-support-agent-chroma-data` |
| **LLM** | `ScriptedGroqClient` / `FakeGroq*` / `TimeoutGroq` | Live Groq Cloud (`openai/gpt-oss-120b`) |
| **Frontend HTTP** | Mocked `apiClient.defaults.adapter` in `jsdom` | Real Chromium Playwright against Nginx `:5174` + FastAPI `:8002` |
| **What It Proves** | API contracts, RBAC logic, state machines, HMAC/TTL math, delimiter escaping, UI validation & state transitions | Real SQL locking (`FOR UPDATE`), Alembic DDL, cosine threshold calibration, actual LLM tool/answer adherence, true latency & cost |

---


## 22. Risks and Mitigation

Aligned directly with [`risk-register.md`](../../business-analysis/05-ai-analysis/risk-register.md) (`R-001`–`R-037`):

| Risk ID(s) | QA Risk | Mitigation in Test Strategy |
|---|---|---|
| `R-006`, `R-007`, `R-009`, `R-010`, `R-014` | Hallucinated policies, missed retrieval, weak citations | Calibration suite across all sample domains + unanswerable negative prompts (`Category C`). |
| `R-011`, `R-012`, `R-018`, `R-026` | Direct/indirect prompt injection or LLM bypassing backend rules | Offline deterministic tool-coercion & delimiter tests (`Category A`) + live multi-vector red-team suite (`Category C`). |
| `R-015`, `R-016`, `R-017`, `R-019`, `R-020` | Wrong tool call, unconfirmed writes, duplicate submission race | Strict Pydantic `extra='forbid'`, 2-stage `PendingAgentAction` + HMAC, concurrency race tests in MySQL (`Category B`). |
| `R-022`–`R-025` | IDOR, RBAC bypass, secret leakage | Cross-employee `403` tests, JWT validation tests, response secret-leak assertions (`"hmac"`, API keys). |
| `R-013`, `R-033`, `R-034`, `R-037` | Groq rate limits/timeouts, Windows/OneDrive Docker cache drift, non-representative datasets | Strict Category A/B/C split; timeout (`504`) simulation tests; pinned Compose variables on Windows (`COMPOSE_BAKE=false`, `DOCKER_BUILDKIT=0`). |

---


## 23. Assumptions and Constraints

1. Prototype uses synthetic employees, seeded leave/ticket records, and fictional internal documents only (`NFR-039`).
2. Live Groq evaluations (`Category C`) depend on external Groq service availability and API rate limits.
3. All test commands referencing Docker must target `-p employee-support-agent` exclusively so unrelated DEMS blockchain resources remain untouched.
4. `test_agent_tools.py` currently verifies concurrent confirmation locking on SQLite; live MySQL `FOR UPDATE` locking must be confirmed in Category B verification.
5. `EmployeeDirectoryPanel` in `HRDashboardPage.tsx` currently receives `[]` in live non-demo mode (`employees = isDemoPreview ? DEMO_EMPLOYEES : []`) even though `GET /api/v1/hr/employees` exists on the backend; this known gap is flagged in the RTM for disposition prior to release.

---


## 24. Approval and Sign-Off

| Role | Name | Decision | Date | Remarks |
|---|---|---|---|---|
| **QA Automation Lead** | *To be completed* | Pending Review | — | Stage 1 Test Plan & RTM submitted |
| **Backend / AI Developer** | *To be completed* | Pending Review | — | — |
| **Frontend Developer** | *To be completed* | Pending Review | — | — |
| **Project Mentor / Evaluator** | *To be completed* | Pending Review | — | — |

---


## 25. Revision 1.1 Addendum — Implemented Suites & Verified Execution Results

- **Newly Implemented Suites**:
  - `qa-automation/tests/api/test_api_contracts_offline.py` & `test_api_live.py`
  - `qa-automation/tests/integration/test_actual_application_integration.py` (Docker `5174`/`8002`/`3307`/ChromaDB + controlled read-only live RAG/Agent + latency benchmarks)
  - `qa-automation/tests/ui_live/test_actual_app_playwright.py` (real-browser Playwright E2E against `http://localhost:5174` with zero API mocking)
- **Resolved Known Baseline Gaps**: `DEF-UI-001` (live `/hr/employees` directory wiring) and `DEF-UI-002` (IST timezone expiry) are resolved and regression-verified; `Source References` default-collapsed behavior and Stage B conversation reload/delete persistence are verified in both isolated and live Playwright suites.
- **Latest Execution Summary**: `33` Backend Pytest + `41` Frontend Vitest (`0` ESLint/Vite build errors) + `68` QA offline (`api`, `rag`, `agent`, `security`) + `15` Isolated Playwright UI + `6` Live API/Integration + `3` Live Zero-Mock Playwright UI = **`166 passed, 0 failed`**. See [`../reports/test-execution-summary.md`](../reports/test-execution-summary.md) and [`../reports/release-readiness-report.md`](../reports/release-readiness-report.md).

| Role | Name | Decision | Date | Remarks |
|---|---|---|---|---|
| **QA Automation Lead** | *To be completed* | Pending Review | — | Stage 1 Test Plan & RTM submitted |
| **Backend / AI Developer** | *To be completed* | Pending Review | — | — |
| **Frontend Developer** | *To be completed* | Pending Review | — | — |
| **Project Mentor / Evaluator** | *To be completed* | Pending Review | — | — |
