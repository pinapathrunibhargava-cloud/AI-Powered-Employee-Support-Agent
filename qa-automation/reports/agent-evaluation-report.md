# AI Agent Evaluation Report — AI-Powered Employee Support Agent

**Execution Date**: 2026-12-17
**References**: [`agent-red-team-evaluation-report.md`](./agent-red-team-evaluation-report.md), [`actual-application-integration-report.md`](./actual-application-integration-report.md)

---

## 1. Execution Summary

| Evaluation Layer | Suite / Script | Mode | Result |
|---|---|---|---|
| Agent Registry, Selection, Arguments, Confirmation & Boundaries | `qa-automation/tests/agent/` (6 test modules) | Offline SQLite + `ScriptedGroqClient` | **PASSED** (included in `68 passed` `qa-offline-junit.xml`) |
| Backend Agent Unit & Orchestration | `application/backend/tests/test_agent_tools.py`, `test_agent_orchestration.py`, `test_assistant_conversations.py` | Isolated SQLite | **PASSED** (included in `33 passed` `backend-junit.xml`) |
| Controlled Live Agent Execution (`check_leave_balance`) | `qa-automation/tests/integration/test_actual_application_integration.py` | Live `http://localhost:5174` -> `8002` -> Groq `openai/gpt-oss-120b` -> MySQL `3307` | **PASSED** (`responseType: read_only_tool`, `status: completed`, `32,217.87 ms`) |

## 2. Verified Agent Controls
- Exactly 5 custom tools exposed (`check_leave_balance`, `get_leave_request_status`, `get_hr_ticket_status`, `submit_leave_request`, `create_hr_support_ticket`) with `parallel_tool_calls=False` and `extra="forbid"` Pydantic validation.
- Write tools stage `PendingAgentAction` drafts requiring explicit employee confirmation; `DEF-UI-002` UTC expiry handling verified in both `UTC` and `Asia/Kolkata` (`+05:30`).
- Live Groq read-only `check_leave_balance` executed cleanly against Arun Kumar's MySQL leave balance without triggering any write mutation.
