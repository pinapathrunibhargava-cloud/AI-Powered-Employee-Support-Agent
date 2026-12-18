# Test Execution Summary — AI-Powered Employee Support Agent

**Execution Date**: 2026-12-17
**Environment**: Windows host + Docker Compose (`employee-support-agent` on `5174` / `8002` / `3307`)

---

## 1. Overall Automated Execution Scorecard

| Suite | Scope / Mode | Result | Duration | Artifact |
|---|---|---|---|---|
| `application/backend/tests` | Offline Pytest (SQLite + Scripted AI) | **33 passed, 0 failed** | 80.02s | `qa-automation/test-results/backend-junit.xml` |
| `application/frontend` (Vitest) | Component & Integration (jsdom + Mocked Axios) | **41 passed (20/20 suites)** | 54s (total w/ lint+build) | `qa-automation/test-results/frontend-vitest.json` |
| `application/frontend` (ESLint + Vite Build) | Static Lint + TypeScript + Production Bundle | **0 errors** | 8.49s (build) | Console output |
| `qa-automation/tests/{api(offline),rag,agent,security}` | Offline QA Suites (SQLite + Cached MiniLM + Scripted AI) | **68 passed, 0 failed** | 127.59s | `qa-automation/test-results/qa-offline-junit.xml` |
| `qa-automation/tests/ui` | Isolated Playwright E2E (Ephemeral Vite + Uvicorn + SQLite) | **15 passed, 0 failed** | 55.13s | `qa-automation/test-results/playwright-isolated-junit.xml` |
| `qa-automation/tests/api` (live) + `qa-automation/tests/integration` | Actual Deployed Stack (`5174`/`8002`/`3307`/ChromaDB + Controlled Live AI) | **6 passed, 0 failed** | 40.56s | `qa-automation/test-results/actual-integration-junit.xml`, `actual-integration-metrics.json` |
| `qa-automation/tests/ui_live` | Actual Deployed-App Playwright E2E (`5174`, Zero Mocking) | **3 passed, 0 failed** | 7.61s | `qa-automation/test-results/playwright-live-junit.xml` |
| **Total Executed Automated Checks** | **Offline + Isolated + Actual Deployed Stack** | **166 passed, 0 failed** | — | All artifacts saved |

---

## 2. Key Verifications Confirmed in This Run

1. **Pre-existing Defect Fixes Held Under Regression**: `DEF-UI-001` (HR Employee Directory live fetch) and `DEF-UI-002` (IST `Asia/Kolkata` UTC confirmation expiry) passed in both isolated and live stacks.
2. **Recent UI/Persistence Enhancements Verified**:
   - Stage A/B persistent conversations (`0005_assistant_conversations`) survived full browser reloads (`page.reload()`) on both isolated SQLite and live MySQL `3307`, and deleted cleanly via `DeleteConversationModal`.
   - `Source References` remained collapsed by default (`aria-expanded="false"`), expanded on user click, and collapsed on second click.
   - Chat composer expanded dynamically on multiline input (`scrollHeight` > initial height).
3. **Production Data & Safety Preserved**: Ticket `TKT-2026-7D54A9`, all 6 indexed UAT documents (`103` chunks), seeded employee/HR accounts, and all DEMS containers remained untouched.
