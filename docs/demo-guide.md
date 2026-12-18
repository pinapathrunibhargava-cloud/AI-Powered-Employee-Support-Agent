# Capstone Demonstration Guide — AI-Powered Employee Support Agent

**Project**: AI-Powered Employee Support Agent
**Target Environment**: Isolated Docker Compose Project `employee-support-agent`

---

## 1. Prerequisites & Application Access

- **Docker Desktop** running with Linux containers.
- Environment configured via root `.env` (based on `application/backend/.env.example`, including a valid `GROQ_API_KEY`; never expose secrets during the demo).
- **Deployed Service Endpoints**:
  - **Frontend UI**: `http://localhost:5174`
  - **Backend API**: `http://localhost:8002` (Swagger/OpenAPI at `http://localhost:8002/docs`)
  - **MySQL Host Port**: `3307`
- **Seeded Demonstration Accounts**: Refer to [`application/backend/README.md`](../application/backend/README.md#development-demonstration-login-credentials) for the predefined Employee (`EMP-1042`, `EMP-1089`, `EMP-1114`) and HR (`HR-0208`, `HR-0215`) demonstration credentials. *(No public signup/registration exists.)*

---

## 2. Starting the Application Safely

From the repository root in PowerShell (see [`setup-and-deployment.md`](./setup-and-deployment.md) for full details):

```powershell
$env:MYSQL_HOST_PORT="3307"
$env:BACKEND_HOST_PORT="8002"
$env:FRONTEND_HOST_PORT="5174"
docker compose -p employee-support-agent up -d
```

Verify `http://localhost:5174/api/v1/health` returns `{"status": "ok", "database": "connected", ...}`.

---

## 3. Step-by-Step Demonstration Sequence

### Part A — Employee Portal & Grounded RAG Assistant
1. **Employee Login**: Open `http://localhost:5174` and sign in using a seeded Employee account from `application/backend/README.md`.
2. **Knowledge-Base Q&A**: Ask questions across the organizational domains (e.g., annual leave entitlement, onboarding steps, VPN/IT setup, expense workflow, workplace policies).
   - *Current UAT Data Note*: The live deployment currently holds **6 uploaded Acme Enterprise `.txt` UAT documents (`103` indexed chunks)** in ChromaDB (`01_HR_and_Employee_Leave_Policy.txt` through `06_Company_Tools_and_Organizational_Information.txt`). These were uploaded for UAT rather than being permanent default seed data.
3. **Source Citations & UI**:
   - Point out that **Source References** renders **collapsed by default**; click to expand and show document title/filename citations, then collapse again.
   - Show the bottom-anchored composer with multiline auto-resize (`Shift+Enter` for newline, `Enter` to send).

### Part B — All Five Controlled AI Agent Capabilities
Demonstrate in the same or a new conversation:
1. **`check_leave_balance`**: *"Check my current leave balance"* -> Executes immediately and displays the 16-day breakdown (`8` Annual, `5` Sick, `3` Casual minus used days).
2. **`submit_leave_request` (Draft + Explicit Confirmation)**: Provide leave type, start/end dates, and reason -> Show that **no leave request is written yet**; an HMAC-protected confirmation draft card (`15`-minute UTC TTL) appears. Click **Confirm & Submit** (or demonstrate **Cancel**) and verify the created `LR-...` reference and updated Leave Requests view.
3. **`create_hr_support_ticket` (Draft + Explicit Confirmation)**: Request an HR support ticket (e.g., payroll/benefits inquiry) -> Review the staged draft card and click **Confirm & Submit** to receive a `TKT-...` reference.
4. **`get_leave_request_status`**: *"What is the status of my leave requests?"* -> Returns only the logged-in employee's requests.
5. **`get_hr_ticket_status`**: *"Check the status of my HR support tickets"* -> Returns only the logged-in employee's tickets.

### Part C — Persistent Conversations
1. Refresh the browser (`F5`) and show the conversation remains listed in **Recent Chats**.
2. Log out and log back in as the same employee -> Confirm conversation history reloads from MySQL.
3. Select a test conversation and click its delete icon -> Confirm in **Delete Conversation** modal and note that submitted leave requests/HR tickets remain intact.

### Part D — HR Operations Dashboard (Supporting Component)
1. Log out and sign in using a seeded HR account from `application/backend/README.md`.
2. Walk through the four operational tabs:
   - **Leave Requests**: Filter Pending/Approved/Rejected and demonstrate review controls.
   - **Support Tickets**: View employee-raised tickets (e.g., `TKT-2026-7D54A9`), status filters, and resolution comment panel.
   - **Employee Info**: Show live employee directory and leave balances (`DEF-UI-001` fix).
   - **Knowledge Base**: Show the 6 indexed UAT documents (`Indexed` status, chunk counts, inspect drawer) and note supported upload formats (`.pdf`, `.docx`, `.txt`, `.md`).

### Part E — Architecture & QA Evidence Wrap-Up
Reference [AI/ML Documentation](../ai-ml/rag/rag-design.md), [Release Readiness Report](../qa-automation/reports/release-readiness-report.md) (`166` automated checks passed), and [UAT Results](../business-analysis/07-backlog-and-uat/uat-results.md) (`26/48` manual UAT scenarios passed, `0` failed, `22` Not Run).

---

## 4. Troubleshooting Quick Checks

- **Groq Errors (`502`/`503`)**: Check network connectivity and that `GROQ_API_KEY` is set in `.env` (restart backend only if `.env` changed).
- **Frontend/API Mismatch**: Ensure `http://localhost:5174/api/v1/health` returns `200` and containers in `employee-support-agent` are healthy.
