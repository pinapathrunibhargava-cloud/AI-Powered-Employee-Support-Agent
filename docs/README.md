# Documentation Index — AI-Powered Employee Support Agent

Welcome to the central technical documentation hub (`docs/`) for the **AI-Powered Employee Support Agent** capstone project.

The application provides an **Employee Portal** centered on an **AI Support Assistant** (grounded ChromaDB RAG + five controlled Groq AI Agent tools + persistent conversations) supported by an **HR Operations Dashboard** for leave reviews, HR support tickets, employee directory inspection, and knowledge-base management.

---

## 1. Technical & Operational Documentation (`docs/`)

| Document | Purpose |
|---|---|
| [Setup and Deployment Guide](./setup-and-deployment.md) | Isolated Docker Compose (`employee-support-agent`) & local setup, environment variables, migrations, and safe operations |
| [API and Database Overview](./api-and-database-overview.md) | High-level FastAPI `/api/v1` endpoint map, MySQL 8.4 entities (`0001`–`0005`), ChromaDB, and RBAC summary |
| [Capstone Demo Guide](./demo-guide.md) | Step-by-step demonstration script for Employee Assistant, 5 Agent tools, persistence, and HR Dashboard |
| [Model Card](./model-card.md) | Configured Groq LLM (`openai/gpt-oss-120b`) and local CPU embedder (`sentence-transformers/all-MiniLM-L6-v2`) |
| [Prompt Card](./prompt-card.md) | `RAG_SYSTEM_PROMPT`, `_build_agent_system_prompt()`, tool rules, and untrusted-content defenses |
| [Project Limitations](./project-limitations.md) | Verified technical, integration, performance, and UAT/testing scope boundaries |
| [AI Usage Log](./ai-usage-log.md) | Transparent separation of development-time AI assistance and runtime AI components |
| [Phase 5A Architecture Audit](./archive/PHASE-5A-AGENT-ARCHITECTURE-AUDIT.md) | Archived pre-implementation architecture blueprint for Phase 5B |
| [Phase 5B Implementation Report](./archive/PHASE-5B-IMPLEMENTATION-REPORT.md) | Archived Phase 5B Agent implementation & verification report |
| [Documentation Audit Report](./archive/DOCUMENTATION-AUDIT-REPORT.md) | Archived read-only audit of `docs/` inventory and diagram separation |
| [AI/ML Documentation Audit Report](./archive/AI-ML-DOCUMENTATION-AUDIT-REPORT.md) | Archived pre-population audit of `ai-ml/` |
| [Backend Foundation README](../application/backend/README.md) | Backend module layout, local venv commands, and demonstration login credentials |

---

## 2. Visual Architecture Diagrams

The finalized technical architecture diagrams are located under `docs/architecture/`:
- [System Architecture Diagram](./architecture/AI-Powered%20Employee%20Support%20Agent%20—%20System%20Architecture.png)
- [Data-Flow Architecture Diagram](./architecture/AI-Powered%20Employee%20Support%20Agent%20—%20Data%20Flow%20Architecture.png)

---

## 3. Cross-Track Documentation

- **Business Analysis (`business-analysis/`)**:
  - [Functional Requirements](../business-analysis/03-requirements/functional-requirements.md) | [Business Rules](../business-analysis/03-requirements/business-rules.md) | [System Workflow](../business-analysis/04-process-workflows/system-workflow.md)
  - [Agent Charter](../business-analysis/05-ai-analysis/agent-charter.md) | [AI Feasibility](../business-analysis/05-ai-analysis/ai-feasibility.md) | [UAT Plan](../business-analysis/07-backlog-and-uat/uat-plan.md) | [UAT Results](../business-analysis/07-backlog-and-uat/uat-results.md)
- **AI/ML Track (`ai-ml/`)**:
  - [RAG Design](../ai-ml/rag/rag-design.md) | [Agent Design](../ai-ml/agent/agent-design.md) | [Security Plan](../ai-ml/security/security-plan.md) | [Evaluation Plan](../ai-ml/evaluations/evaluation-plan.md)
  - [Embeddings](../ai-ml/embeddings/README.md) | [Datasets](../ai-ml/evaluations/datasets/README.md) | [Results](../ai-ml/evaluations/results/README.md) | [Tracing](../ai-ml/tracing/README.md)
- **QA Automation (`qa-automation/`)**:
  - [QA Test Plan](../qa-automation/test-planning/test-plan.md) | [Requirements Traceability Matrix](../qa-automation/test-planning/requirements-traceability-matrix.md)
  - [Test Execution Summary](../qa-automation/reports/test-execution-summary.md) | [Release Readiness Report](../qa-automation/reports/release-readiness-report.md)
