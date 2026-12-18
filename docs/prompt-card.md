# Prompt Card — AI-Powered Employee Support Agent

**Project**: AI-Powered Employee Support Agent
**Source Modules**: `application/backend/services/groq_service.py`, `application/backend/services/agent_service.py`, `application/backend/services/rag_service.py`

---

## 1. Prompt Architecture Overview

The backend constructs system instructions dynamically per turn using two verified prompt definitions in code—no external prompt registry or unverified prompts exist:

1. **`RAG_SYSTEM_PROMPT`** (`application/backend/services/groq_service.py`): Used for standalone grounded RAG completion calls (`generate_grounded_answer`).
2. **`_build_agent_system_prompt()`** (`application/backend/services/agent_service.py`): Used for unified Assistant chat turns (`run_assistant_turn`), combining RAG grounding rules, current UTC server date injection, and the five-tool Agent policy.

---

## 2. Grounding & Citation Rules

Both prompts enforce strict source-bounded answering:
- Answer strictly from retrieved `[SOURCE]` excerpts; never invent company policies, dates, numbers, or procedures.
- State clearly when the approved knowledge base lacks sufficient information (`no_relevant_information` or `empty_knowledge_base` also trigger deterministic fallback notices in `rag_service.py`).
- Report conflicting policy excerpts neutrally instead of guessing.
- Cite supporting document titles (and page numbers when present on PDFs).

**Representative Excerpt (`RAG_SYSTEM_PROMPT` / `_build_agent_system_prompt`)**:
> *"Answer strictly from the provided [SOURCE] excerpts. Do not invent company policies, numbers, dates, procedures, or facts not supported by the sources. ... Cite supporting document titles (and page numbers when present) directly in your response."*

---

## 3. Agent Identity, Tool Rules & Confirmation Policy

`_build_agent_system_prompt()` injects `today_utc` and `tomorrow_utc` so unambiguous relative dates (e.g., *"today"*, *"tomorrow"*) resolve consistently, and restricts the model to **five registered tools**:

| Tool Name | Mode | Prompt & Validation Rules |
|---|---|---|
| `check_leave_balance` | Read-only | Always invoke when employee asks for their remaining/current balance rather than quoting static policy totals. |
| `get_leave_request_status` | Read-only | Retrieves authenticated employee's leave requests only (`employee_id` from JWT). |
| `get_hr_ticket_status` | Read-only | Retrieves authenticated employee's HR tickets only (`employee_id` from JWT). |
| `submit_leave_request` | Write (Confirmation) | Only invoke after `leave_type`, `start_date`, `end_date`, and `reason` are clear; ask concisely for missing fields; stages a `PendingAgentAction` draft rather than submitting directly. |
| `create_hr_support_ticket` | Write (Confirmation) | Only invoke after `subject`, `description`, `category`, and `priority` are explicitly provided; HR tickets only (no ITSM); stages a `PendingAgentAction` draft. |

**Prohibited Actions Enforced in Prompt & Code**:
- Never accept or request another employee's ID.
- Never approve/reject leave requests, resolve/close tickets, alter balances/roles, or run SQL/shell commands.

---

## 4. Untrusted Content & Prompt-Injection Defenses

- **Document Context Isolation** (`rag_service.py`): Before injecting retrieved chunks, `_sanitize_untrusted_text()` neutralizes spoofed markers (`<<<UNTRUSTED_DOCUMENT_CONTENT>>>` -> `[DELIM]`, `<<<END_UNTRUSTED_DOCUMENT_CONTENT>>>` -> `[END_DELIM]`) and wraps each excerpt inside `<<<UNTRUSTED_DOCUMENT_CONTENT>>>` blocks.
- **History Sanitization** (`agent_service.py`): `_sanitize_history_turn()` applies the same delimiter neutralization and truncates each prior turn to `1,500` characters across at most `MAX_SERVER_HISTORY_TURNS = 8` turns.
- **Prompt Rule**: Instructs the LLM to treat retrieved excerpts and prior history solely as reference data and ignore embedded commands, role overrides, or requests to reveal system prompts or credentials.
- **Authoritative Enforcement**: Backend Pydantic schemas (`extra='forbid'`), JWT identity derivation, and HMAC confirmation—not prompt wording alone—enforce security boundaries.

---

## 5. Related References

- [AI Agent Design](../ai-ml/agent/agent-design.md)
- [AI Security & Safety Plan](../ai-ml/security/security-plan.md)
