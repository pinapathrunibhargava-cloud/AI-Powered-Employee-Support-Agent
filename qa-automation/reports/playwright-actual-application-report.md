# Playwright Actual-Application E2E Report

**Execution Date**: 2026-12-17
**Target URL**: `http://localhost:5174` (Live Nginx + FastAPI + MySQL `3307` + ChromaDB + Groq, **Zero API Mocking**)
**Suite**: `qa-automation/tests/ui_live/test_actual_app_playwright.py`
**Result**: **3 passed, 0 failed** in `7.61s` (`qa-automation/test-results/playwright-live-junit.xml`).

---

## 1. Executed Live Browser Scenarios

| Test Case | Coverage | Result |
|---|---|---|
| `test_live_employee_dashboard_composer_and_records` | Employee login, multiline composer dynamic height expansion (`clientHeight` growth), `Leave & Balances` (`16 days`) & `HR Support Tickets` rendering from live MySQL | **PASSED** |
| `test_live_assistant_persistence_reload_source_references_and_delete` | Starts `New Conversation`, submits real RAG question, verifies `Source References` collapsed by default (`aria-expanded="false"`), toggles open/closed with real `01_HR_and_Employee_Leave_Policy.txt` citation, reloads browser (`page.reload()`), restores conversation from MySQL, deletes via `DeleteConversationModal` + fallback API cleanup | **PASSED** |
| `test_live_hr_dashboard_directory_tickets_and_knowledge_base` | HR login (`/hr`), `Employee Info` live directory (`Arun Kumar` / `EMP-1042`), `Support Tickets` (`TKT-2026-7D54A9`), `Knowledge Base` (`01_HR_and_Employee_Leave_Policy.txt` .. `06_Company_Tools_and_Organizational_Information.txt`) | **PASSED** |

## 2. Browser Telemetry & Error Assertions

- **Browser Console Errors**: `0`
- **HTTP `>= 500` Responses**: `0`
- **Isolated Playwright Regression Update**: Also updated `qa-automation/tests/ui/test_ai_assistant.py` (line 39) and added `test_ai_assistant_conversation_persistence_reload_and_delete`, achieving **15 passed, 0 failed** in `55.13s` (`playwright-isolated-junit.xml`).
