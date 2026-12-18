# API Test Report — AI-Powered Employee Support Agent

**Execution Date**: 2026-12-17
**Suites**:
- Offline API Contract & Security Suite: `qa-automation/tests/api/test_api_contracts_offline.py` (part of `qa-offline-junit.xml`)
- Live API Contract & RBAC Suite: `qa-automation/tests/api/test_api_live.py` (part of `actual-integration-junit.xml`)

---

## 1. Coverage Summary

| Suite | Mode | Checks Covered | Status |
|---|---|---|---|
| `test_api_contracts_offline.py` | Isolated SQLite (`TestClient`) | OpenAPI schema endpoints, `/health`, `POST /auth/logout`, malformed JWT `401`, wrong HTTP method `405`, invalid leave/ticket `422`, cross-employee conversation GET/DELETE ownership isolation (`403`/`404`) | **PASSED** |
| `test_api_live.py` | Live Backend (`http://localhost:8002`) | Live `/health`, Employee & HR login + `/me` + `/logout`, Employee->HR `403` and HR->Employee `403` RBAC, 16-day leave balance, `TKT-2026-7D54A9`, `6` paginated KB docs (`total >= 6`), live conversation create/list/cross-user isolation/delete cleanup | **PASSED** |
