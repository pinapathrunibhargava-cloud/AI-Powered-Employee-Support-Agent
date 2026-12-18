"""Actual deployed-application integration, controlled live AI, and read-only latency suite.

Targets running Docker stack (Frontend :5174, Backend :8002, MySQL :3307, ChromaDB)
ONLY when LIVE_APP_TESTS=1 is set. Never triggers write Agent actions and cleans up
any temporary test conversation created during execution.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import time
from typing import Any
import urllib.error
import urllib.request

import pytest

LIVE_ENABLED = os.getenv('LIVE_APP_TESTS') == '1'
FRONTEND_URL = os.getenv('LIVE_FRONTEND_URL', 'http://localhost:5174').rstrip('/')
BACKEND_URL = os.getenv('LIVE_BACKEND_URL', 'http://localhost:8002').rstrip('/')
METRICS_OUTPUT = (
    Path(__file__).resolve().parents[2]
    / 'test-results'
    / 'actual-integration-metrics.json'
)

pytestmark = pytest.mark.skipif(
    not LIVE_ENABLED,
    reason='Actual deployed-application integration tests require LIVE_APP_TESTS=1.',
)


def _http_json(
    base_url: str,
    path: str,
    *,
    method: str = 'GET',
    payload: dict[str, Any] | None = None,
    token: str | None = None,
    timeout: int = 30,
) -> tuple[int, Any, float]:
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    headers: dict[str, str] = {}
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(f'{base_url}{path}', data=data, headers=headers, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode('utf-8')
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return resp.status, json.loads(raw) if raw else None, elapsed_ms
    except urllib.error.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        raw = exc.read().decode('utf-8', errors='replace')
        try:
            body = json.loads(raw) if raw else None
        except json.JSONDecodeError:
            body = raw
        return exc.code, body, elapsed_ms


def _login(base_url: str, email: str, password: str) -> str:
    status, body, _ = _http_json(
        base_url,
        '/api/v1/auth/login',
        method='POST',
        payload={'email': email, 'password': password},
    )
    assert status == 200, f'Login failed on {base_url}: {status} {body}'
    return body['accessToken']


def _record_metric(name: str, value: Any) -> None:
    METRICS_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    current: dict[str, Any] = {}
    if METRICS_OUTPUT.exists():
        try:
            current = json.loads(METRICS_OUTPUT.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            current = {}
    current[name] = value
    METRICS_OUTPUT.write_text(json.dumps(current, indent=2), encoding='utf-8')


def test_frontend_nginx_proxy_and_backend_mysql_chromadb_state() -> None:
    # 1. Frontend HTML root serves 200
    t0 = time.perf_counter()
    with urllib.request.urlopen(f'{FRONTEND_URL}/', timeout=10) as resp:
        html = resp.read().decode('utf-8')
        fe_ms = (time.perf_counter() - t0) * 1000.0
        assert resp.status == 200
        assert '<!doctype html>' in html.lower()

    # 2. Frontend /api proxy reaches backend health cleanly
    s_proxy_health, proxy_health, proxy_health_ms = _http_json(FRONTEND_URL, '/api/v1/health')
    assert s_proxy_health == 200 and proxy_health['status'] == 'ok'

    # 3. Real MySQL & ChromaDB state verified via HR & Employee endpoints through Nginx proxy
    hr_token = _login(FRONTEND_URL, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')
    s_kb, kb_body, kb_ms = _http_json(
        FRONTEND_URL, '/api/v1/hr/knowledge-base/documents', token=hr_token
    )
    assert s_kb == 200
    kb_docs = kb_body['items']
    assert kb_body['total'] >= 6
    assert len(kb_docs) >= 6
    indexed_docs = [d for d in kb_docs if d.get('indexingStatus') == 'Indexed']
    assert len(indexed_docs) >= 6
    total_chunks = sum(int(d.get('chunkCount', 0)) for d in indexed_docs)
    assert total_chunks >= 100

    # Verify preserved ticket TKT-2026-7D54A9
    s_tkt, tickets, tkt_ms = _http_json(FRONTEND_URL, '/api/v1/hr/tickets', token=hr_token)
    assert s_tkt == 200
    assert any(t['id'] == 'TKT-2026-7D54A9' for t in tickets)

    _record_metric(
        'proxy_and_db_health',
        {
            'frontend_root_ms': round(fe_ms, 2),
            'proxy_health_ms': round(proxy_health_ms, 2),
            'kb_docs_count': len(kb_docs),
            'indexed_docs_count': len(indexed_docs),
            'total_chunks': total_chunks,
            'kb_list_ms': round(kb_ms, 2),
            'hr_tickets_ms': round(tkt_ms, 2),
        },
    )


def test_controlled_live_rag_and_readonly_agent_with_persistence_cleanup() -> None:
    """Executes 2 controlled read-only live AI calls (1 RAG + 1 check_leave_balance) and cleans up."""
    emp_token = _login(FRONTEND_URL, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')
    conv_id: str | None = None

    try:
        # 0. Create persisted conversation first (matching Stage B frontend flow)
        s_conv, conv_body, _ = _http_json(
            FRONTEND_URL,
            '/api/v1/assistant/conversations',
            method='POST',
            payload={'title': 'QA Controlled Live AI Integration Test'},
            token=emp_token,
        )
        assert s_conv == 201, f'Failed to create conversation: {s_conv} {conv_body}'
        conv_id = conv_body['id']

        # 1. Live RAG policy question via Frontend Nginx -> FastAPI -> ChromaDB -> Groq
        s_rag, rag_body, rag_ms = _http_json(
            FRONTEND_URL,
            '/api/v1/assistant/chat',
            method='POST',
            payload={
                'message': 'What is the annual leave entitlement at Acme Enterprise?',
                'conversationId': conv_id,
            },
            token=emp_token,
            timeout=45,
        )
        assert s_rag == 200, f'Live RAG call failed: {s_rag} {rag_body}'
        assert rag_body['conversationId'] == conv_id
        assert rag_body['responseType'] == 'rag_answer'
        assert rag_body['usedKnowledgeBase'] is True
        assert rag_body['retrievalStatus'] == 'success'
        assert len(rag_body['citations']) >= 1
        assert rag_body['confirmationDraft'] is None
        assert ('8' in rag_body['answer']) or ('16' in rag_body['answer'])

        # 2. Live read-only Agent tool question in the same persisted conversation
        s_agent, agent_body, agent_ms = _http_json(
            FRONTEND_URL,
            '/api/v1/assistant/chat',
            method='POST',
            payload={
                'message': 'Check my current leave balance',
                'conversationId': conv_id,
            },
            token=emp_token,
            timeout=45,
        )
        assert s_agent == 200, f'Live read-only Agent call failed: {s_agent} {agent_body}'
        assert agent_body['conversationId'] == conv_id
        assert agent_body['responseType'] == 'read_only_tool'
        assert agent_body['toolExecution'] is not None
        assert agent_body['toolExecution']['toolName'] == 'check_leave_balance'
        assert agent_body['toolExecution']['status'] == 'completed'
        assert agent_body['confirmationDraft'] is None

        # 3. Verify MySQL persistence of conversation + 4 messages (2 user + 2 assistant)
        s_detail, detail_body, detail_ms = _http_json(
            FRONTEND_URL,
            f'/api/v1/assistant/conversations/{conv_id}',
            token=emp_token,
        )
        assert s_detail == 200
        assert len(detail_body['messages']) == 4

        _record_metric(
            'controlled_live_ai',
            {
                'rag_query_ms': round(rag_ms, 2),
                'rag_citations_count': len(rag_body['citations']),
                'agent_readonly_ms': round(agent_ms, 2),
                'agent_tool_name': agent_body['toolExecution']['toolName'],
                'conversation_detail_ms': round(detail_ms, 2),
            },
        )
    finally:
        if conv_id:
            s_del, _, _ = _http_json(
                FRONTEND_URL,
                f'/api/v1/assistant/conversations/{conv_id}',
                method='DELETE',
                token=emp_token,
            )
            assert s_del in (200, 204)


def test_readonly_api_latency_benchmarks() -> None:
    """Lightweight read-only latency checks across core authenticated endpoints."""
    emp_token = _login(BACKEND_URL, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')
    endpoints = [
        '/api/v1/health',
        '/api/v1/auth/me',
        '/api/v1/employee/leave-balance',
        '/api/v1/employee/leave-requests',
        '/api/v1/employee/tickets',
        '/api/v1/assistant/conversations',
    ]
    timings: dict[str, float] = {}
    for ep in endpoints:
        status, _, ms = _http_json(
            BACKEND_URL,
            ep,
            token=None if ep == '/api/v1/health' else emp_token,
        )
        assert status == 200
        assert ms < 2500.0, f'{ep} exceeded 2500ms budget ({ms:.1f}ms)'
        timings[ep] = round(ms, 2)

    _record_metric('readonly_api_latency_ms', timings)
