"""Live API contract, RBAC, and safety verification against deployed backend (port 8002)."""

from __future__ import annotations

import os
import urllib.error
import urllib.request
import json
from typing import Any

import pytest

LIVE_ENABLED = os.getenv('LIVE_APP_TESTS') == '1'
BACKEND_URL = os.getenv('LIVE_BACKEND_URL', 'http://localhost:8002').rstrip('/')

pytestmark = pytest.mark.skipif(
    not LIVE_ENABLED,
    reason='Live application API tests require LIVE_APP_TESTS=1 against running Docker backend.',
)


def _request_json(
    path: str,
    *,
    method: str = 'GET',
    payload: dict[str, Any] | None = None,
    token: str | None = None,
) -> tuple[int, Any]:
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    headers: dict[str, str] = {}
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(f'{BACKEND_URL}{path}', data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode('utf-8')
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode('utf-8', errors='replace')
        try:
            body = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            body = raw
        return exc.code, body


def _login(email: str, password: str) -> str:
    status, body = _request_json(
        '/api/v1/auth/login',
        method='POST',
        payload={'email': email, 'password': password},
    )
    assert status == 200, f'Login failed: {status} {body}'
    return body['accessToken']


def test_live_health_auth_and_rbac() -> None:
    status, health = _request_json('/api/v1/health')
    assert status == 200
    assert health['status'] == 'ok'

    emp_token = _login('arun.kumar@acme-enterprise.demo', 'Employee@2026')
    hr_token = _login('priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    # /auth/me verification
    s_emp, me_emp = _request_json('/api/v1/auth/me', token=emp_token)
    assert s_emp == 200 and me_emp['role'] == 'employee'
    s_hr, me_hr = _request_json('/api/v1/auth/me', token=hr_token)
    assert s_hr == 200 and me_hr['role'] == 'hr'

    # Unauthenticated and cross-role RBAC checks
    assert _request_json('/api/v1/auth/me')[0] == 401
    assert _request_json('/api/v1/hr/employees', token=emp_token)[0] == 403
    assert _request_json('/api/v1/hr/leave-requests', token=emp_token)[0] == 403
    assert _request_json('/api/v1/hr/knowledge-base/documents', token=emp_token)[0] == 403
    assert _request_json('/api/v1/employee/leave-balance', token=hr_token)[0] == 403

    # Logout endpoint responds cleanly
    assert _request_json('/api/v1/auth/logout', method='POST', token=emp_token)[0] == 200


def test_live_employee_and_hr_read_endpoints_and_preserved_records() -> None:
    emp_token = _login('arun.kumar@acme-enterprise.demo', 'Employee@2026')
    hr_token = _login('priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    s_bal, bal = _request_json('/api/v1/employee/leave-balance', token=emp_token)
    assert s_bal == 200
    assert bal['annualTotal'] == 8
    assert bal['sickTotal'] == 5
    assert bal['casualTotal'] == 3
    assert bal['totalEntitlement'] == 16

    s_lr, leave_reqs = _request_json('/api/v1/employee/leave-requests', token=emp_token)
    assert s_lr == 200 and isinstance(leave_reqs, list)

    s_tk, tickets = _request_json('/api/v1/employee/tickets', token=emp_token)
    assert s_tk == 200 and isinstance(tickets, list)

    s_hr_emp, hr_emps = _request_json('/api/v1/hr/employees', token=hr_token)
    assert s_hr_emp == 200 and len(hr_emps) >= 5

    s_hr_tk, hr_tickets = _request_json('/api/v1/hr/tickets', token=hr_token)
    assert s_hr_tk == 200
    assert any(t['id'] == 'TKT-2026-7D54A9' for t in hr_tickets)

    s_kb, kb_body = _request_json('/api/v1/hr/knowledge-base/documents', token=hr_token)
    assert s_kb == 200
    assert kb_body['total'] >= 6
    assert len(kb_body['items']) >= 6


def test_live_conversation_crud_and_cleanup() -> None:
    arun_token = _login('arun.kumar@acme-enterprise.demo', 'Employee@2026')
    meera_token = _login('meera.nair@acme-enterprise.demo', 'Employee@2026')

    conv_id: str | None = None
    try:
        s_create, created = _request_json(
            '/api/v1/assistant/conversations',
            method='POST',
            payload={'title': 'QA Live API Smoke Conversation'},
            token=arun_token,
        )
        assert s_create == 201
        conv_id = created['id']

        s_list, listed = _request_json('/api/v1/assistant/conversations', token=arun_token)
        assert s_list == 200
        assert any(c['id'] == conv_id for c in listed)

        # Cross-employee isolation on live MySQL
        s_other, _ = _request_json(f'/api/v1/assistant/conversations/{conv_id}', token=meera_token)
        assert s_other in (403, 404)
    finally:
        if conv_id:
            s_del, _ = _request_json(
                f'/api/v1/assistant/conversations/{conv_id}',
                method='DELETE',
                token=arun_token,
            )
            assert s_del in (200, 204)
