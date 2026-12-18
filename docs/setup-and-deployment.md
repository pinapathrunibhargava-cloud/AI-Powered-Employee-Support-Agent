# Setup and Deployment Guide — AI-Powered Employee Support Agent

**Compose Project Name**: `employee-support-agent`
**Deployed Host Ports**: Frontend `5174`, Backend `8002`, MySQL `3307`

---

## 1. Prerequisites

- **Docker Desktop** (Linux containers engine running) with Docker Compose v2.
- **Groq API Key** (`GROQ_API_KEY`) for live LLM inference (`openai/gpt-oss-120b`).
- *(Optional for local non-Docker dev/tests)*: Python 3.12+ and Node.js 20+.

## 2. Relevant Execution Structure

- [`docker-compose.yml`](../docker-compose.yml) — Defines `mysql`, `backend`, and `frontend` services, isolated network `employee-support-agent-network`, and named persistent volumes.
- [`application/backend/Dockerfile`](../application/backend/Dockerfile) — Installs CPU PyTorch + Python dependencies and pre-downloads `sentence-transformers/all-MiniLM-L6-v2` into `/app/model_cache`.
- [`application/backend/entrypoint.sh`](../application/backend/entrypoint.sh) — Waits for MySQL, runs `alembic upgrade head`, runs `python -m db.init_db` (idempotent seed), and starts `uvicorn main:app`.
- [`deployment/docker/frontend.Dockerfile`](../deployment/docker/frontend.Dockerfile) — Builds the Vite React bundle and serves it via Nginx, proxying `/api/` to `backend:8000`.

## 3. Environment Configuration (`.env.example` Reference)

Create a root `.env` (or `application/backend/.env` for local runs) based on [`application/backend/.env.example`](../application/backend/.env.example). Never commit `.env` or expose secrets.

| Variable | Purpose | Default / Example |
|---|---|---|
| `APP_ENV`, `API_V1_PREFIX` | Runtime mode and API prefix | `development`, `/api/v1` |
| `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` | MySQL 8.4 connection settings | `mysql` (Docker) / `localhost`, `3306`, `employee_support_db` |
| `MYSQL_HOST_PORT`, `BACKEND_HOST_PORT`, `FRONTEND_HOST_PORT` | Host port bindings in `docker-compose.yml` | `3307`, `8002`, `5174` (Compose defaults: `3306`/`8000`/`5173`) |
| `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | HS256 JWT signing | `HS256`, `480` min |
| `SEED_DEMO_DATA` | Idempotent seed toggle on startup | `true` |
| `KB_STORAGE_DIR`, `KB_MAX_FILE_SIZE_MB`, `KB_CHUNK_SIZE`, `KB_CHUNK_OVERLAP` | Knowledge-base limits | `/app/data`, `15` MB, `1000`, `150` |
| `EMBEDDING_MODEL`, `EMBEDDING_DEVICE` | Local CPU SentenceTransformer | `sentence-transformers/all-MiniLM-L6-v2`, `cpu` |
| `CHROMA_PERSIST_DIRECTORY`, `CHROMA_COLLECTION_NAME` | ChromaDB persistence | `/app/data/chromadb`, `employee_support_knowledge` |
| `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_TEMPERATURE`, `GROQ_TIMEOUT_SECONDS` | Groq LLM settings | *(secret)*, `openai/gpt-oss-120b`, `0.2`, `30` |
| `RAG_TOP_K`, `RAG_RELEVANCE_THRESHOLD` | Retrieval tuning | `5`, `0.35` |
| `AGENT_ACTION_SIGNING_SECRET`, `AGENT_CONFIRMATION_TTL_MINUTES`, `AGENT_MAX_TOOL_ITERATIONS` | Agent draft security & bounds | *(secret)*, `15`, `3` |

## 4. Safe Docker Compose Startup

> [!CAUTION]
> **Protect Unrelated Docker Projects (DEMS Blockchain)**: Always scope every command with `-p employee-support-agent`. **NEVER** run `docker system prune`, global `docker volume prune`, `docker container prune`, `docker compose down -v`, or commands targeting unrelated DEMS containers/networks/volumes.

On Windows (PowerShell), disable BuildKit/Bake when building from OneDrive paths to avoid build cache stalls:

```powershell
$env:COMPOSE_BAKE='false'
$env:DOCKER_BUILDKIT='0'
$env:MYSQL_HOST_PORT="3307"
$env:BACKEND_HOST_PORT="8002"
$env:FRONTEND_HOST_PORT="5174"

docker compose -p employee-support-agent up -d --build
```

## 5. Service URLs & Health Verification

- **Frontend**: `http://localhost:5174`
- **Frontend Proxy Health**: `http://localhost:5174/api/v1/health`
- **Backend Direct**: `http://localhost:8002` (OpenAPI docs: `http://localhost:8002/docs`)
- **MySQL Host Port**: `localhost:3307`

## 6. Database Migrations & Persistent Volumes

- **Automatic Migrations**: `entrypoint.sh` executes `alembic upgrade head` (`0001` through `0005_assistant_conversations`) followed by idempotent `python -m db.init_db`. Existing balances, requests, tickets, and conversations are never reset on restart.
- **Persistent Named Volumes**:
  - `employee_support_agent_mysql_data` (`/var/lib/mysql`)
  - `employee_support_agent_documents` (`/app/data`)
  - `employee_support_agent_chroma_data` (`/app/data/chromadb`)

## 7. Safe Shutdown

Stop containers **without** deleting volumes:

```powershell
docker compose -p employee-support-agent stop
```

## 8. Troubleshooting

- **Windows OneDrive BuildKit Failure**: Ensure `$env:COMPOSE_BAKE='false'` and `$env:DOCKER_BUILDKIT='0'` are set before `--build`.
- **Single-Service Rebuild**: Rebuild only frontend or backend without disturbing MySQL/volumes using `docker compose -p employee-support-agent up -d --no-deps --build frontend` (or `backend`).
- **Port Conflict**: Override `FRONTEND_HOST_PORT`, `BACKEND_HOST_PORT`, or `MYSQL_HOST_PORT` before running `docker compose -p employee-support-agent up -d`.
