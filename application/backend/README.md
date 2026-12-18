# Backend — AI-Powered Employee Support Agent

Modular FastAPI + SQLAlchemy 2.0 + MySQL 8.4 + Alembic + ChromaDB + Groq backend.

## Architecture

- `main.py` — FastAPI app factory, CORS middleware, `/health`, and `/api/v1` router mounting.
- `core/` — Environment configuration (`config.py`), bcrypt password hashing and PyJWT token helpers (`security.py`), controlled exception handlers (`exceptions.py`).
- `db/` — SQLAlchemy `Base` (`base.py`), session/engine management (`session.py`), idempotent seed logic (`seed.py`), and database readiness/init runner (`init_db.py`).
- `models/` — Relational models: `Employee`, `LeaveBalance`, `LeaveRequest`, `HRTicket`, `TicketComment`, `KnowledgeDocument`, `DocumentChunk`, `PendingAgentAction`, `AssistantConversation`, and `AssistantMessage`.
- `schemas/` — Pydantic v2 schemas serializing camelCase JSON aligned with `application/frontend/src/types/`.
- `services/` — Business rules, ownership checks, balance validations, document processing, CPU embeddings (`all-MiniLM-L6-v2`), ChromaDB indexing/retrieval, Groq LLM orchestration (`openai/gpt-oss-120b`), 5 controlled Agent tools, and persistent conversations.
- `api/` — Dependency-injected JWT/role guards (`deps.py`) and `/api/v1` routers (`auth`, `employees`, `leave`, `tickets`, `knowledge_base`, `assistant`).
- `alembic/` — Schema migrations (`0001_initial_schema.py` through `0005_assistant_conversations.py`).

## Default Leave Balance Structure (16 Days)

Every employee balance record uses a consistent **16-day default annual entitlement**:

| Category | Default Total | Description |
|---|---:|---|
| Annual Leave | 8 days | Standard planned time off |
| Sick Leave | 5 days | Medical rest and health-related absence |
| Casual Leave | 3 days | Short-notice personal errands |
| **Total Entitlement** | **16 days** | `annualTotal + sickTotal + casualTotal` |

## Development Demonstration Login Credentials

Passwords are stored exclusively as **bcrypt hashes** in MySQL. For local development and demonstration:

| Role | Name | Email | Password |
|---|---|---|---|
| `employee` | Arun Kumar | `arun.kumar@acme-enterprise.demo` | `Employee@2026` |
| `employee` | Meera Nair | `meera.nair@acme-enterprise.demo` | `Employee@2026` |
| `employee` | Rohan Verma | `rohan.verma@acme-enterprise.demo` | `Employee@2026` |
| `hr` | Priya Sharma | `priya.sharma@acme-enterprise.demo` | `HrAdmin@2026` |
| `hr` | Vikram Rao | `vikram.rao@acme-enterprise.demo` | `HrAdmin@2026` |

## API Contracts (`/api/v1`)

- `POST /api/v1/auth/login` — Email & password authentication returning `{ accessToken, tokenType, user }`.
- `GET /api/v1/auth/me` — Returns authenticated user profile and authoritative role.
- `POST /api/v1/auth/logout` — Authenticated session logout acknowledgment.
- `GET /api/v1/employee/profile` — Employee profile + leave balance (`employee` role).
- `GET /api/v1/employee/leave-balance` — Authenticated employee's 16-day leave balance (`employee` role).
- `GET /api/v1/employee/leave-requests` / `POST /api/v1/employee/leave-requests` / `GET /api/v1/employee/leave-requests/{id}` — Ownership-enforced leave operations (`employee` role).
- `GET /api/v1/employee/tickets` / `POST /api/v1/employee/tickets` / `GET /api/v1/employee/tickets/{id}` / `GET|POST /api/v1/employee/tickets/{id}/comments` — Ownership-enforced HR tickets (`employee` role).
- `GET /api/v1/hr/employees` — Employee directory with leave balances (`hr` role).
- `GET /api/v1/hr/leave-requests` / `PATCH /api/v1/hr/leave-requests/{id}` — Leave review and approve/reject decisions (`hr` role).
- `GET /api/v1/hr/tickets` / `PATCH /api/v1/hr/tickets/{id}` / `GET|POST /api/v1/hr/tickets/{id}/comments` — Ticket status & resolution updates (`hr` role).
- `GET|POST /api/v1/hr/knowledge-base/documents` (plus detail, retry, index, rebuild, and delete routes) — HR document ingestion, chunking, and ChromaDB indexing (`hr` role).
- `GET /api/v1/assistant/status`, `GET|POST /api/v1/assistant/conversations`, `GET|DELETE /api/v1/assistant/conversations/{id}`, `POST /api/v1/assistant/chat`, `POST /api/v1/assistant/confirm`, `POST /api/v1/assistant/actions/{action_id}/cancel` — Grounded RAG Q&A, 5-tool AI Agent orchestration, explicit confirmation, and persistent conversations (`employee` role).

## Running Locally (PowerShell)

```powershell
Set-Location application\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python -m db.init_db
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Running Tests

```powershell
Set-Location application\backend
pytest -v
```
