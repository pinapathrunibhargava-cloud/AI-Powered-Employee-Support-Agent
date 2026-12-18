# AI Usage Disclosure and Log — AI-Powered Employee Support Agent

**Project**: AI-Powered Employee Support Agent (Integrated Capstone Project)
**Purpose**: Transparent separation between development-time AI coding assistance and runtime AI components integrated into the application.

---

## 1. Development-Time AI Assistance

- **Tools Used**: Agentic AI coding assistance (Antigravity) was used during software development, debugging, test authoring, and documentation drafting.
- **Activities Assisted**:
  - Scaffolding and refactoring React/TypeScript UI components and FastAPI/SQLAlchemy backend modules.
  - Authoring offline unit/integration/Playwright tests and organizing QA/AI-ML/architecture documentation.
  - Investigating defect root causes (such as `DEF-UI-001` and `DEF-UI-002`).
- **Human Review & Verification Responsibility**:
  - All AI-assisted code, database migrations, configurations, and documentation were subject to human review and automated verification (`166` automated checks executed, ESLint/TypeScript/Vite build checks, and manual UAT workflows).
  - *Note*: No historical session timestamps, prompt logs, token consumption figures, or estimated percentages of AI-generated code are fabricated here, as those telemetry logs were not systematically captured.

---

## 2. Runtime AI Components Inside the Application

The delivered application embeds the following **runtime AI capabilities** as core product features:

| Component | Technology / Model | Runtime Role | Guardrails |
|---|---|---|---|
| **LLM Inference & Tool Calling** | Groq-hosted `openai/gpt-oss-120b` (`groq>=0.13.0`, `temp=0.2`) | Generates grounded answers from `[SOURCE]` excerpts and requests one of 5 authorized tools (`parallel_tool_calls=False`) | System prompts, delimiter sanitization, max `3` iterations, no direct MySQL access |
| **Local Semantic Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` (CPU, `384`-d L2-normalized) | Encodes HR-uploaded document chunks and employee queries for cosine retrieval in ChromaDB (`employee_support_knowledge`) | Local CPU execution; no external embedding API |
| **RAG Grounding** | `rag_service.py` (`top_k=5`, threshold `0.35`, max `8,000` chars) | Supplies verified organizational context and `SourceCitationResponse` citations | Explicit fallback notices when no relevant knowledge exists |
| **Controlled AI Agent** | `agent_service.py` + `agent_tools.py` | Routes read-only lookups and stages expiring (`15`m) HMAC-SHA256 confirmation drafts for leave/ticket creation | Pydantic `extra='forbid'`, JWT identity binding, mandatory human confirmation before writes |

---

## 3. Related References

- [Model Card](./model-card.md)
- [Prompt Card](./prompt-card.md)
- [Project Limitations](./project-limitations.md)
- [AI Security & Safety Plan](../ai-ml/security/security-plan.md)
