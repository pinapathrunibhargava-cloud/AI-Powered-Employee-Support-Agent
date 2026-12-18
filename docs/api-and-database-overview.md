# API and Database Overview — AI-Powered Employee Support Agent

**API Base Path**: `/api/v1` (`application/backend/api/v1/router.py`)
**Persistence**: MySQL 8.4 (SQLAlchemy 2.0 + Alembic `0001`–`0005`) & Persistent ChromaDB

---

## 1. Backend API Overview (`/api/v1`)

*(See interactive OpenAPI schema at `http://localhost:8002/docs` for full request/response payloads.)*

| Domain | Endpoints & Methods | Access Guard | Source Module |
|---|---|---|---|
| **Health** | `GET /api/v1/health` | Public | `api/v1/router.py` |
| **Authentication** | `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout` | Public (`login`) / Authenticated (`me`, `logout`) | `api/v1/auth.py` |
| **Employee Profile & Leave** | `GET /api/v1/employee/profile`, `GET /api/v1/employee/leave-balance`, `GET|POST /api/v1/employee/leave-requests`, `GET /api/v1/employee/leave-requests/{id}` | `require_employee` + ownership | `api/v1/employees.py`, `api/v1/leave.py` |
| **Employee HR Tickets** | `GET|POST /api/v1/employee/tickets`, `GET /api/v1/employee/tickets/{id}`, `GET|POST /api/v1/employee/tickets/{id}/comments` | `require_employee` + ownership | `api/v1/tickets.py` |
| **AI Assistant & Conversations** | `GET /api/v1/assistant/status`, `GET|POST /api/v1/assistant/conversations`, `GET|DELETE /api/v1/assistant/conversations/{id}`, `POST /api/v1/assistant/chat` | `require_employee` + ownership | `api/v1/assistant.py` |
| **Agent Confirmation** | `POST /api/v1/assistant/confirm`, `POST /api/v1/assistant/actions/{action_id}/cancel` | `require_employee` + ownership + HMAC | `api/v1/assistant.py` |
| **HR Operations** | `GET /api/v1/hr/employees`, `GET /api/v1/hr/leave-requests`, `PATCH /api/v1/hr/leave-requests/{id}`, `GET /api/v1/hr/tickets`, `PATCH /api/v1/hr/tickets/{id}`, `GET|POST /api/v1/hr/tickets/{id}/comments` | `require_hr` | `api/v1/{employees,leave,tickets}.py` |
| **HR Knowledge Base** | `POST|GET /api/v1/hr/knowledge-base/documents`, detail/retry/index/rebuild/delete routes under `/api/v1/hr/knowledge-base/documents/*` | `require_hr` | `api/v1/knowledge_base.py` |

---

## 2. MySQL 8.4 Database Schema & Migrations

### SQLAlchemy Entities (`application/backend/models/`)

| Table / Model | Primary Responsibility | Key Relationships |
|---|---|---|
| `employees` (`Employee`) | Employee/HR identity, bcrypt `password_hash`, `role` (`employee` / `hr`), department, status | Parent of balances, requests, tickets, actions, conversations |
| `leave_balances` (`LeaveBalance`) | Fixed 16-day entitlement (`8` Annual + `5` Sick + `3` Casual) & used counts | 1-to-1 with `employees` |
| `leave_requests` (`LeaveRequest`) | Employee leave applications (`Pending` / `Approved` / `Rejected`), HR decision notes & reviewer | Belongs to `employees` |
| `hr_tickets` (`HRTicket`) & `ticket_comments` (`TicketComment`) | HR support tickets (`Open` / `In Progress` / `Resolved` / `Closed`) and HR/employee comments | Belongs to `employees`; `hr_tickets` has many `ticket_comments` |
| `knowledge_documents` (`KnowledgeDocument`) & `document_chunks` (`DocumentChunk`) | Uploaded KB metadata, extraction/indexing status, and persisted text chunks (`1000`/`150`) | Uploaded by HR `employees`; `knowledge_documents` has many `document_chunks` |
| `pending_agent_actions` (`PendingAgentAction`) | Expiring (`15`m), HMAC-SHA256-signed write drafts (`Pending`, `Confirmed`, `Executed`, `Cancelled`, `Expired`, `Failed`) | Belongs to `employees` |
| `assistant_conversations` (`AssistantConversation`) & `assistant_messages` (`AssistantMessage`) | Persistent employee threads and chronological turns (`metadata_json` for citations, tool results, drafts) | Belongs to `employees`; cascade-deletes messages |

### Alembic Migration History (`application/backend/alembic/versions/`)
1. `0001_initial_schema.py` — Employees, leave balances, leave requests, HR tickets, ticket comments.
2. `0002_knowledge_base_tables.py` — `knowledge_documents` and `document_chunks`.
3. `0003_document_indexing_status.py` — Vector indexing status/count/error columns on `knowledge_documents`.
4. `0004_pending_agent_actions.py` — `pending_agent_actions` confirmation table.
5. `0005_assistant_conversations.py` — `assistant_conversations` and `assistant_messages`.

---

## 3. Vector Database (ChromaDB)

- **Collection**: `employee_support_knowledge` (`hnsw:space=cosine`), persisted under `CHROMA_PERSIST_DIRECTORY`.
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (`384`-d L2-normalized CPU vectors).
- **MySQL Sync**: `indexing_service.py` embeds `document_chunks` from MySQL and upserts deterministic `{document_id}::chunk_{chunk_index}` vectors into ChromaDB (no employee PII stored in vector metadata).

## 4. Security & Authorization Boundaries

- **JWT & Role Separation**: HS256 Bearer tokens (`api/deps.py`) enforce strict separation between `require_employee` and `require_hr`; no public `/register` or `/signup` exists.
- **Ownership & No Direct LLM SQL**: All self-service queries and conversations filter by `current_user.id`. **The LLM never directly accesses MySQL**—it only invokes the 5 controlled backend tools via `agent_service.py`.
