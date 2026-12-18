# AI-Powered Employee Support Agent

An integrated enterprise-style capstone application combining **AI/ML GenAI**, **Business Analysis**, and **QA Automation** into a unified employee support platform.

---

## 1. Project Overview

Organizations frequently maintain HR, IT, onboarding, and workplace policies across scattered documents while employees wait on manual HR intervention for routine leave lookups, submissions, and support inquiries.

The **AI-Powered Employee Support Agent** addresses this by uniting:
- **AI Support Assistant (Primary Employee-Facing Component)**: Grounded Retrieval-Augmented Generation (RAG) over HR-uploaded company documents, persistent conversations, and five controlled self-service AI Agent tools.
- **HR Operations Dashboard (Supporting Operational Interface)**: Role-restricted workspace for HR personnel to review/approve/reject leave requests, triage and resolve HR support tickets, inspect the employee directory, and upload/index organizational knowledge documents.

---

## 2. Key Features

> **Access Model**: There is **no public signup or self-registration**. Accounts are pre-seeded with strict separation between `employee` and `hr` roles.

### Employee Portal
- Secure JWT-based employee login (`/login` -> `/employee`).
- **AI Support Assistant**: Conversational interface with bottom-anchored, dynamically resizing composer (`Enter` to send, `Shift+Enter` for newline).
- **Grounded RAG Responses**: Answers strictly from HR-uploaded documents with collapsible **Source References** citations (collapsed by default).
- **Persistent Conversations**: Server-persisted threads (`Recent Chats`) retained across browser refreshes and logout/login, with modal confirmation for deletion (without deleting committed leave requests or tickets).
- **Five Controlled Agent Tools**: Read-only leave/ticket lookups and explicit-confirmation leave/ticket submissions.
- **Leave & Ticket Views**: Self-service leave balance (`8` Annual + `5` Sick + `3` Casual = `16` days), leave request submission/history, and HR support ticket creation/tracking.

### HR Dashboard
- Role-protected HR login (`/login` -> `/hr`).
- **Leave Request Review**: Filter (`Pending`/`Approved`/`Rejected`), inspect balances, and approve or reject requests with remarks.
- **HR Support Ticket Management**: Filter, update statuses (`Open`/`In Progress`/`Resolved`/`Closed`), and add HR resolution comments.
- **Employee Directory**: View employee profiles and real-time leave balances.
- **Knowledge Base Management**: Upload `.pdf`, `.docx`, `.txt`, or `.md` files (`<= 15 MB`), inspect extracted chunks, retry/rebuild indexing, and delete documents.

---

## 3. AI Architecture and Agent Capabilities

- **RAG Pipeline**: Uploaded documents are extracted (`pypdf`, `python-docx`, UTF-8/CP1252), split into `1,000`-character chunks (`150` overlap), embedded locally on CPU via `sentence-transformers/all-MiniLM-L6-v2` (`384`-dimensional L2-normalized vectors), and stored in persistent **ChromaDB** (`employee_support_knowledge`, cosine HNSW).
- **Grounded Answers & Fallbacks**: Relevant chunks (`top_k=5`, cosine threshold `>= 0.35`, max `2` primary chunks/doc, `<= 8,000` context chars) are wrapped in `<<<UNTRUSTED_DOCUMENT_CONTENT>>>` delimiters and sent to **Groq** (`openai/gpt-oss-120b`, `temperature=0.2`). When no relevant chunks exist (`empty_knowledge_base` or `no_relevant_information`), the assistant returns a safe fallback notice rather than fabricating answers.
- **RAG vs. Agent Tool Calling**: Policy/knowledge questions use RAG retrieval, whereas personal data lookups and write requests use native Groq function calling (`parallel_tool_calls=False`, max `3` iterations) over **exactly five authorized tools**:

| # | Tool Name | Mode | Confirmation Required |
|---:|---|---|---|
| 1 | `check_leave_balance` | Read-only | No |
| 2 | `get_leave_request_status` | Read-only | No |
| 3 | `get_hr_ticket_status` | Read-only | No |
| 4 | `submit_leave_request` | Write | **Yes** (`15`-min UTC TTL, HMAC-SHA256 draft) |
| 5 | `create_hr_support_ticket` | Write | **Yes** (`15`-min UTC TTL, HMAC-SHA256 draft) |

- **Control Boundaries**: The LLM **cannot** directly access MySQL, approve/reject leave, resolve tickets, alter roles/balances, or create IT (ITSM) tickets. Employee identity is always derived from the validated JWT.

---

## 4. Technology Stack

| Layer | Technologies & Versions |
|---|---|
| **Frontend** | React `18.3.1`, TypeScript `5.7.2`, Vite `5.4.x`, Tailwind CSS `3.4.17`, Radix UI, Lucide React `0.469.0`, React Router `6.28.0`, Axios `1.7.9`, Nginx `1.27-alpine` |
| **Backend** | Python `3.12`, FastAPI `>=0.115.0`, Uvicorn `>=0.32.0`, SQLAlchemy `>=2.0.36`, Alembic `>=1.14.0`, Pydantic `>=2.9.0`, `pypdf`, `python-docx` |
| **Relational Database** | MySQL `8.4` (`pymysql >=1.1.1`) |
| **Vector Database** | ChromaDB `>=1.0.0` (`PersistentClient`, collection `employee_support_knowledge`) |
| **Embedding Model** | `sentence-transformers>=3.0.0` (`sentence-transformers/all-MiniLM-L6-v2`, CPU, `384`-d) |
| **LLM Provider & Model** | Groq API (`groq>=0.13.0`, model `openai/gpt-oss-120b`) |
| **Auth & Security** | PyJWT `>=2.9.0` (HS256), `bcrypt>=4.2.0`, HMAC-SHA256 confirmation signing |
| **Containerization** | Docker & Docker Compose (`employee-support-agent`) |
| **Testing & CI** | Pytest `>=8.3.0`, Vitest `2.1.8`, Playwright (Python), ESLint `9.17.0`, GitHub Actions (`.github/workflows/ci.yml`) |

---

## 5. System Architecture

`Browser -> React Frontend (Nginx / Vite) -> FastAPI Backend (/api/v1) -> Authorized Services -> MySQL 8.4 / ChromaDB / Groq API`

- **Frontend**: Renders the Employee and HR UIs; Nginx proxies `/api/` to `backend:8000` inside Docker (Vite proxies `/api` locally).
- **Backend**: Enforces JWT authentication, RBAC (`require_employee` / `require_hr`), input/tool validation (`extra="forbid"`), RAG retrieval, and Agent confirmation.
- **MySQL & ChromaDB**: MySQL stores relational employee, leave, ticket, KB chunk, pending action, and conversation records; ChromaDB stores chunk embeddings without employee PII.
- **External Groq LLM**: Receives delimited context and closed 5-tool schemas; never touches MySQL directly.

**Finalized Architecture Diagrams**:
- [System Architecture Diagram](./docs/architecture/AI-Powered%20Employee%20Support%20Agent%20—%20System%20Architecture.png)
- [Data-Flow Architecture Diagram](./docs/architecture/AI-Powered%20Employee%20Support%20Agent%20—%20Data%20Flow%20Architecture.png)

---

## 6. Project Structure

```text
AI-Powered-Employee-Support-Agent/
├── application/
│   ├── frontend/           # React + TypeScript + Vite UI & Vitest integration tests
│   ├── backend/            # FastAPI API, SQLAlchemy models, Alembic (0001-0005), services, Pytest
│   └── data/               # Sample Markdown corpus (01-05) & local runtime KB directories
├── business-analysis/      # Requirements, user stories, Gherkin, workflows, As-Is/To-Be PNGs, UAT
├── ai-ml/                  # RAG, Agent, Security, Embeddings, Evaluation & Tracing docs
├── qa-automation/          # Test plan, RTM, Pytest/Playwright suites, datasets, reports & results
├── docs/                   # Setup, API/DB, Demo Guide, Model/Prompt Cards, Limitations, Diagrams
├── deployment/docker/      # frontend.Dockerfile & nginx.conf
├── .github/workflows/      # ci.yml GitHub Actions workflow
├── docker-compose.yml      # Isolated Compose stack (employee-support-agent)
└── .gitignore              # Excludes .env, .venv, node_modules, caches & internal dev logs
```

---

## 7. Prerequisites

- **Docker Deployment**: Docker Desktop with Docker Compose v2 (Linux containers engine) and a valid `GROQ_API_KEY`.
- **Local Non-Docker Development**:
  - Python `3.12`
  - Node.js `20` and `npm`
  - Running MySQL `8.4` instance (e.g., local MySQL or the Compose `mysql` service)
  - Valid `GROQ_API_KEY`

---

## 8. Environment Configuration

The repository uses **two distinct environment templates** for different execution modes. They serve separate purposes and are **not interchangeable**:

1. **Docker Compose configuration (root [`.env.example`](./.env.example))**
   Used when running the full stack with Docker Compose.
   - **MySQL**: Runs inside Docker and already uses preconfigured demonstration defaults (not intended for production use) (`MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`) — no separate MySQL installation or manual credential setup is required for Docker deployment.
   - **Demo Accounts & Auth**: Predefined Employee and HR demonstration accounts are seeded automatically on first startup (`SEED_DEMO_DATA=true`), and JWT authentication works automatically when users log in.
   - **Local Secrets**: `JWT_SECRET_KEY` (JWT token signing) and `AGENT_ACTION_SIGNING_SECRET` (HMAC signing for Agent action confirmations) are generated locally for each deployment into your `.env` file using the PowerShell command in Section 9.
   - **Groq API Key**: Set `GROQ_API_KEY` in `.env` for live RAG and AI Agent responses.

2. **Local non-Docker backend configuration ([`application/backend/.env.example`](./application/backend/.env.example))**
   Used only when running the FastAPI backend directly on your host outside Docker:
   ```powershell
   Copy-Item .env.example .env
   ```
   (Run from `application/backend/`.) This template contains backend-specific variables (such as `MYSQL_HOST=localhost`, `KB_STORAGE_DIR`, `CHROMA_PERSIST_DIRECTORY`, and `CORS_ORIGINS`) and must be configured separately from the root Docker `.env`.

> **Security**: Actual `.env` files must never be committed. They are excluded by `.gitignore`, while both `.env.example` templates remain tracked.

---

## 9. Run the Complete Application Using Docker Compose (Recommended)

> **Port Defaults vs. Isolated Overrides**: `docker-compose.yml` defaults to host ports `5173` (frontend), `8000` (backend), and `3306` (MySQL). If those ports are already occupied on your host, set `FRONTEND_HOST_PORT`, `BACKEND_HOST_PORT`, and `MYSQL_HOST_PORT` (for example `5174`, `8002`, `3307`).
> **Docker Safety**: Always scope commands with `-p employee-support-agent`. Never run global `docker system prune`, `down -v`, or touch unrelated Docker projects (such as DEMS containers/networks/volumes).

From the project root (`AI-Powered-Employee-Support-Agent/`):

1. **Create your local `.env` from the Docker template** (if `.env` already exists, it is preserved rather than overwritten):
   ```powershell
   if (-not (Test-Path .env)) {
       Copy-Item .env.example .env
       Write-Host "Created local .env file."
   } else {
       Write-Host "Existing .env found. Keeping current configuration."
   }
   ```
2. **Generate unique local `JWT_SECRET_KEY` and `AGENT_ACTION_SIGNING_SECRET` values** (run this when initially setting up a new deployment, not every time the application starts):
   ```powershell
   $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
   $b1 = New-Object byte[] 32
   $b2 = New-Object byte[] 32
   $rng.GetBytes($b1)
   $rng.GetBytes($b2)
   $rng.Dispose()

   $jwt = ([BitConverter]::ToString($b1) -replace '-','').ToLower()
   $hmac = ([BitConverter]::ToString($b2) -replace '-','').ToLower()

   $envPath = (Resolve-Path .env).Path
   $lines = [System.IO.File]::ReadAllLines($envPath)

   $jwtFound = $false
   $hmacFound = $false

   for ($i = 0; $i -lt $lines.Length; $i++) {
       if ($lines[$i] -match '^JWT_SECRET_KEY=') {
           $lines[$i] = "JWT_SECRET_KEY=$jwt"
           $jwtFound = $true
       }
       elseif ($lines[$i] -match '^AGENT_ACTION_SIGNING_SECRET=') {
           $lines[$i] = "AGENT_ACTION_SIGNING_SECRET=$hmac"
           $hmacFound = $true
       }
   }

   if (-not $jwtFound -or -not $hmacFound) {
       throw "Required secret variables were not found in .env. No updated file was written."
   }

   [System.IO.File]::WriteAllLines(
       $envPath,
       $lines,
       [System.Text.UTF8Encoding]::new($false)
   )

   Write-Host "Generated both local security secrets successfully."
   ```
   - Both secrets are independently generated 256-bit random values, and neither secret is printed.
   - The command verifies that both variables exist before writing and saves `.env` as UTF-8 without BOM.
   - Never commit `.env`.
3. **Add your `GROQ_API_KEY`** in `.env` (replace `paste_groq_key_here`). Optionally adjust `MYSQL_HOST_PORT`, `BACKEND_HOST_PORT`, or `FRONTEND_HOST_PORT` if default ports are occupied.
4. *(Optional)* Set non-conflicting host ports and Windows BuildKit compatibility flags in the current shell:
   ```powershell
   $env:COMPOSE_BAKE='false'
   $env:DOCKER_BUILDKIT='0'
   $env:MYSQL_HOST_PORT='3307'
   $env:BACKEND_HOST_PORT='8002'
   $env:FRONTEND_HOST_PORT='5174'
   ```
5. **Validate, build, and start the isolated stack**:
   ```powershell
   docker compose -f docker-compose.yml config --quiet
   docker compose -p employee-support-agent up -d --build
   ```
6. **Check container status and access the application** (use `5173`/`8000` if using defaults):
   ```powershell
   docker compose -p employee-support-agent ps
   ```
   - Frontend: `http://localhost:5174` (or `http://localhost:5173`)
   - Backend Health & API Docs: `http://localhost:8002/api/v1/health` and `http://localhost:8002/docs`
7. **View logs and stop safely (preserving all persistent volumes)**:
   ```powershell
   docker compose -p employee-support-agent logs -f backend
   docker compose -p employee-support-agent stop
   ```

### Demo Login Credentials

| Field | Employee Account | HR Account |
|---|---|---|
| Name | Arun Kumar | Priya Sharma |
| Employee ID | EMP-1042 | HR-0208 |
| Email | [arun.kumar@acme-enterprise.demo](mailto:arun.kumar@acme-enterprise.demo) | [priya.sharma@acme-enterprise.demo](mailto:priya.sharma@acme-enterprise.demo) |
| Password | Employee@2026 | HrAdmin@2026 |
| Role | Employee | HR |

- **Employee Account**: Accesses employee-facing features, including the AI Support Agent, leave requests, and HR support ticket management.
- **HR Account**: Accesses HR dashboard features, including leave request approvals/rejections, HR ticket management, employee directory, and knowledge-base document uploads.
- **Security Note**: These are demonstration credentials for fictional seeded accounts only and must never be reused in production.

---

## 10. Run the Backend Separately (Local Development)

Requires a running MySQL instance matching `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD` in `application/backend/.env`:

```powershell
Set-Location application\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
Copy-Item .env.example .env   # then set GROQ_API_KEY, JWT_SECRET_KEY, MySQL settings

alembic upgrade head
python -m db.init_db
uvicorn main:app --reload --host 0.0.0.0 --port 8002
```

- Health: `http://localhost:8002/health` and `http://localhost:8002/api/v1/health`
- Swagger OpenAPI: `http://localhost:8002/docs`

---

## 11. Run the Frontend Separately (Local Development)

```powershell
Set-Location application\frontend
npm ci
npm run dev
```

- Development server runs at `http://localhost:5173` (`strictPort: true` in `vite.config.ts`) and proxies `/api` to `VITE_DEV_PROXY_TARGET` (default `http://localhost:8002`).
- Supported `package.json` scripts: `npm run dev`, `npm run build` (`tsc -b && vite build`), `npm run lint` (`eslint .`), `npm run preview`, `npm test` (`vitest run`), `npm run test:watch`.

---

## 12. Database and Persistent Storage

- **MySQL 8.4**: Managed via SQLAlchemy 2.0 and Alembic migrations `0001_initial_schema` through `0005_assistant_conversations` (`employees`, `leave_balances`, `leave_requests`, `hr_tickets`, `ticket_comments`, `knowledge_documents`, `document_chunks`, `pending_agent_actions`, `assistant_conversations`, `assistant_messages`).
- **Idempotent Seeding**: `python -m db.init_db` seeds predefined demonstration accounts and initial records only when missing, without resetting modified data on restart. See [`docs/demo-guide.md`](./docs/demo-guide.md) for demonstration login access.
- **Persistent Docker Volumes**:
  - `employee_support_agent_mysql_data` (`/var/lib/mysql`)
  - `employee_support_agent_documents` (`/app/data`)
  - `employee_support_agent_chroma_data` (`/app/data/chromadb`, ChromaDB collection `employee_support_knowledge`)

---

## 13. API Overview

All application endpoints are mounted under `/api/v1` (`auth`, `employee`, `hr`, `knowledge-base`, `assistant`) alongside `/health`. Interactive schemas are available at `/docs` on the running backend, and a full endpoint/table summary is documented in [`docs/api-and-database-overview.md`](./docs/api-and-database-overview.md).

---

## 14. Testing and Quality Assurance

The commands in this section are written for Windows 10/11 using PowerShell. Linux and macOS users must adapt the commands to their respective shells. All mandatory offline and isolated automated suites run locally **without** Docker, MySQL, `.env`, `GROQ_API_KEY`, manual copying of files into containers, or custom `PYTHONPATH` values.

### 14.1 Fresh Clone Prerequisites and Setup

**Mandatory prerequisites** for local automated testing:
- **Python `3.12`** (with `pip` and `venv`)
- **Node.js `20` LTS and `npm`**
- **Git** and **Windows PowerShell**
- **Playwright Chromium** browser binary (installed below)

Run the following setup commands **from the repository root** (`AI-Powered-Employee-Support-Agent/`). Both `application/backend/requirements.txt` and `qa-automation/requirements-ui.txt` are installed into the same `application\backend\.venv` intentionally because the isolated Playwright harness (`qa-automation/tests/ui/conftest.py`) launches `isolated_server.py` using `sys.executable` and requires the backend dependencies.

```powershell
# 1. Verify Python 3.12 is installed
py -3.12 --version

# 2. Create the virtual environment using Python 3.12
py -3.12 -m venv application\backend\.venv

# 3. Upgrade pip
.\application\backend\.venv\Scripts\python.exe -m pip install --upgrade pip

# 4. Verify the virtual environment version
.\application\backend\.venv\Scripts\python.exe --version

# 5. Install backend dependencies using CPU PyTorch
.\application\backend\.venv\Scripts\python.exe -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -r application\backend\requirements.txt

# 6. Install Playwright UI dependencies into the same environment
.\application\backend\.venv\Scripts\python.exe -m pip install -r qa-automation\requirements-ui.txt

# 7. Install Playwright Chromium
.\application\backend\.venv\Scripts\python.exe -m playwright install chromium

# 8. Install frontend dependencies using npm ci inside application/frontend
Push-Location application\frontend
npm ci
Pop-Location
```

> **Note**: All test commands below invoke `.\application\backend\.venv\Scripts\python.exe` directly, so manual virtual-environment activation is not required.

### 14.2 Mandatory Offline and Isolated Test Suites

Run each suite **from the repository root** using PowerShell (`Push-Location` / `Pop-Location` returns you to the repository root after directory-scoped commands):

```powershell
# 1. Backend Pytest (33 tests)
Push-Location application\backend
.\.venv\Scripts\python.exe -m pytest -v
Pop-Location

# 2. Frontend Vitest (41 tests — sequential worker flags for stability)
Push-Location application\frontend
npx vitest run --maxWorkers=1 --minWorkers=1
Pop-Location

# 3. Frontend ESLint
Push-Location application\frontend
npm run lint
Pop-Location

# 4. Frontend Production Build
Push-Location application\frontend
npm run build
Pop-Location

# 5. Offline API Contract Tests
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/api/test_api_contracts_offline.py

# 6. RAG Evaluation Tests
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/rag

# 7. Agent Evaluation Tests
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/agent

# 8. Security / Red-Team Tests
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/security

# 9. Isolated Playwright UI Tests (15 tests; spawns ephemeral Uvicorn + Vite)
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/ui
```

### 14.3 Optional Live Application Tests

The live suites are **optional** and **not required** to run or pass any of the mandatory offline suites in Section 14.2. By default, they are skipped unless `LIVE_APP_TESTS=1` is set.

**Prerequisites for optional live tests**:
- **Docker Desktop** running the isolated stack from Section 9 (`docker compose -p employee-support-agent up -d --build`) with a valid `GROQ_API_KEY` configured in root `.env` (never expose or commit `.env`).
- **Port alignment between `.env.example` and live tests**:

  | Service | `.env.example` defaults | Current live-test configuration |
  |---|---:|---:|
  | Frontend | 5173 | 5174 |
  | Backend | 8000 | 8002 |
  | MySQL | 3306 | 3307 |

  If using the documented default live-test URLs (`http://localhost:5174` and `http://localhost:8002`), configure `FRONTEND_HOST_PORT`, `BACKEND_HOST_PORT`, and `MYSQL_HOST_PORT` in your own root `.env` to match the live-test configuration (or override `LIVE_FRONTEND_URL` and `LIVE_BACKEND_URL` below).
- **Indexed Knowledge-Base Document**: At least one uploaded and indexed knowledge-base document (via the HR Dashboard) is required for live RAG citation verification.

Run **from the repository root** in PowerShell:

```powershell
$env:LIVE_APP_TESTS = '1'
# Optional URL overrides if not using 5174 / 8002:
# $env:LIVE_FRONTEND_URL = 'http://localhost:5174'
# $env:LIVE_BACKEND_URL  = 'http://localhost:8002'

# Live API Contract & RBAC Tests
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/api/test_api_live.py

# Live Integration & Controlled AI Checks
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/integration

# Live Zero-Mock Playwright UI Tests
.\application\backend\.venv\Scripts\python.exe -m pytest -v qa-automation/tests/ui_live

Remove-Item Env:LIVE_APP_TESTS -ErrorAction SilentlyContinue
```

### 14.4 Recorded Verification Summary

An evaluator can execute the mandatory offline and isolated suites on a fresh machine after installing the prerequisites in Section 14.1. The recorded test counts below represent results from our verified runs and are not a guarantee of identical results on every environment.

| Test Suite | Result |
|---|---|
| Backend Pytest | `33 passed` |
| Frontend Vitest | `41 passed` |
| Offline QA Suites | `68 passed` |
| Isolated Playwright UI | `15 passed` |
| Controlled Live Integration and AI Checks | `6 passed` |
| Live Zero-Mock Playwright UI | `3 passed` |
| **Total Automated Tests** | **`166 passed, 0 failed`** |

- **Manual UAT** (`business-analysis/07-backlog-and-uat/uat-results.md`): **`26 passed`**, **`0 failed`**, **`22 not run`** across **`48 total scenarios`**.
- **GitHub Actions CI**: Git repository initialized, initial commit created and pushed to GitHub, and the full `.github/workflows/ci.yml` workflow manually executed on `main` with all jobs passing (including Playwright) and successful workflow results captured.

---

## 15. Security and Project Limitations

- HS256 JWT authentication, strict `employee`/`hr` RBAC, employee ownership checks, Pydantic `extra="forbid"` tool schemas, delimiter sanitization, and mandatory HMAC-SHA256 confirmation (`15`-min TTL, single-use replay protection).
- **No direct LLM-to-MySQL access**; secrets remain outside Git.
- Capstone prototype using fictional demonstration data—no scanned PDF OCR, no custom fine-tuning, no external HRMS/payroll integration, and no multi-user load testing. See [`docs/project-limitations.md`](./docs/project-limitations.md).

---

## 16. Documentation Index

- **Technical (`docs/`)**: [Docs Index](./docs/README.md) | [Setup & Deployment](./docs/setup-and-deployment.md) | [API & Database](./docs/api-and-database-overview.md) | [Demo Guide](./docs/demo-guide.md) | [Model Card](./docs/model-card.md) | [Prompt Card](./docs/prompt-card.md) | [Limitations](./docs/project-limitations.md) | [AI Usage Log](./docs/ai-usage-log.md)
- **Architecture Diagrams**: [System Architecture PNG](./docs/architecture/AI-Powered%20Employee%20Support%20Agent%20—%20System%20Architecture.png) | [Data Flow PNG](./docs/architecture/AI-Powered%20Employee%20Support%20Agent%20—%20Data%20Flow%20Architecture.png)
- **Business Analysis (`business-analysis/`)**: [Requirements](./business-analysis/03-requirements/functional-requirements.md) | [Business Rules](./business-analysis/03-requirements/business-rules.md) | [User Stories](./business-analysis/03-requirements/user-stories.md) | [Gherkin](./business-analysis/03-requirements/gherkin-acceptance-criteria.md) | [System Workflow](./business-analysis/04-process-workflows/system-workflow.md) | [As-Is PNG](./business-analysis/04-process-workflows/AS-IS%20PROCESS%20—%20CURRENT%20EMPLOYEE%20SUPPORT%20AND%20HR%20OPERATIONS.png) | [To-Be PNG](./business-analysis/04-process-workflows/TO-BE%20PROCESS%20—%20AI-POWERED%20EMPLOYEE%20SUPPORT%20AND%20HR%20OPERATIONS.png) | [UAT Plan](./business-analysis/07-backlog-and-uat/uat-plan.md) | [UAT Results](./business-analysis/07-backlog-and-uat/uat-results.md)
- **AI/ML (`ai-ml/`)**: [RAG Design](./ai-ml/rag/rag-design.md) | [Agent Design](./ai-ml/agent/agent-design.md) | [Security Plan](./ai-ml/security/security-plan.md) | [Evaluation Plan](./ai-ml/evaluations/evaluation-plan.md)
- **QA Automation (`qa-automation/`)**: [Test Plan](./qa-automation/test-planning/test-plan.md) | [RTM](./qa-automation/test-planning/requirements-traceability-matrix.md) | [Test Execution Summary](./qa-automation/reports/test-execution-summary.md) | [Release Readiness](./qa-automation/reports/release-readiness-report.md)

---

## 17. Troubleshooting

- **Port Conflicts**: Override `FRONTEND_HOST_PORT`, `BACKEND_HOST_PORT`, and `MYSQL_HOST_PORT` before running `docker compose -p employee-support-agent up -d`.
- **Containers Not Starting / Windows BuildKit Stalls**: Set `$env:COMPOSE_BAKE='false'` and `$env:DOCKER_BUILDKIT='0'` before `--build`; inspect logs with `docker compose -p employee-support-agent logs <service>`.
- **MySQL Connection Failures**: Confirm `employee-support-agent-mysql` is `healthy` (`docker compose -p employee-support-agent ps`) and credentials match `.env`.
- **Missing/Expired Groq Key or Quota Errors (`502`/`503`)**: Update `GROQ_API_KEY` in root `.env` and recreate only the backend container (`docker compose -p employee-support-agent up -d --no-deps --force-recreate backend`).
- **Frontend API Connection Errors**: Verify `/api/v1/health` returns `200` and `CORS_ORIGINS` / `VITE_DEV_PROXY_TARGET` match your host ports.
- **Knowledge Indexing Errors**: Ensure uploaded files are non-empty `.pdf`/`.docx`/`.txt`/`.md` (`<= 15 MB`) with extractable text (scanned image-only PDFs are unsupported).

---

## 18. Project Status

- Integrated capstone prototype implemented (`AI-Powered Employee Support Agent`).
- `166` automated tests recorded as passed with `0` failures (`33` Backend Pytest, `41` Frontend Vitest, `68` Offline QA, `15` Isolated Playwright UI, `6` Controlled Live Integration/AI, `3` Live Zero-Mock Playwright UI).
- Manual UAT (`business-analysis/07-backlog-and-uat/uat-results.md`): `26` passed, `0` failed, `22` not run (`48` total scenarios).
- Live Groq RAG and read-only Agent verified.
- Git repository initialized and pushed to GitHub; full GitHub Actions CI workflow (`.github/workflows/ci.yml`) successfully executed on `main`, including Playwright.
