"""Offline API contract, HTTP method, validation, and security tests for FastAPI."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[3] / 'application' / 'backend'
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from api.deps import get_db  # noqa: E402
from core.config import get_settings  # noqa: E402
from db.base import Base  # noqa: E402
from db.seed import seed_initial_data  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    db_file = tmp_path / 'api_qa_offline.db'
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{db_file}')
    monkeypatch.setenv('JWT_SECRET_KEY', 'qa-api-offline-secret-key-0123456789')
    monkeypatch.setenv('AGENT_ACTION_SIGNING_SECRET', 'qa-api-offline-hmac-key')
    get_settings.cache_clear()

    engine = create_engine(f'sqlite:///{db_file}', connect_args={'check_same_thread': False})
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)
    with TestingSession() as db:
        seed_initial_data(db)

    def _override_db() -> Generator[Session, None, None]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    get_settings.cache_clear()


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post('/api/v1/auth/login', json={'email': email, 'password': password})
    assert resp.status_code == 200, resp.text
    return {'Authorization': f"Bearer {resp.json()['accessToken']}"}


def test_openapi_schema_and_health_contract(api_client: TestClient) -> None:
    health = api_client.get('/api/v1/health')
    assert health.status_code == 200
    assert health.json().get('status') == 'ok'

    openapi = api_client.get('/openapi.json')
    assert openapi.status_code == 200
    paths = openapi.json()['paths']
    for expected_path in (
        '/api/v1/auth/login',
        '/api/v1/auth/me',
        '/api/v1/auth/logout',
        '/api/v1/employee/leave-balance',
        '/api/v1/employee/leave-requests',
        '/api/v1/employee/tickets',
        '/api/v1/assistant/chat',
        '/api/v1/assistant/conversations',
        '/api/v1/hr/employees',
        '/api/v1/hr/leave-requests',
        '/api/v1/hr/tickets',
        '/api/v1/hr/knowledge-base/documents',
    ):
        assert expected_path in paths


def test_auth_logout_and_malformed_token_handling(api_client: TestClient) -> None:
    headers = _login(api_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')
    logout_res = api_client.post('/api/v1/auth/logout', headers=headers)
    assert logout_res.status_code == 200
    assert 'message' in logout_res.json()

    assert api_client.get('/api/v1/auth/me', headers={'Authorization': 'Bearer invalid.jwt.token'}).status_code == 401
    assert api_client.get('/api/v1/auth/me').status_code == 401


def test_http_method_validation_and_malformed_payloads(api_client: TestClient) -> None:
    headers = _login(api_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')

    # Wrong HTTP methods rejected cleanly
    assert api_client.get('/api/v1/auth/login').status_code == 405
    assert api_client.delete('/api/v1/employee/leave-balance', headers=headers).status_code == 405

    # Invalid JSON / missing required fields return 422
    bad_leave = api_client.post(
        '/api/v1/employee/leave-requests',
        json={'leaveType': 'InvalidType', 'startDate': '2027-10-10', 'endDate': '2027-10-09', 'reason': ''},
        headers=headers,
    )
    assert bad_leave.status_code == 422

    bad_ticket = api_client.post(
        '/api/v1/employee/tickets',
        json={'category': 'ITSM Incident', 'priority': 'Urgent', 'subject': '', 'description': ''},
        headers=headers,
    )
    assert bad_ticket.status_code == 422


def test_conversation_ownership_isolation_on_get_and_delete(api_client: TestClient) -> None:
    arun_headers = _login(api_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')
    meera_headers = _login(api_client, 'meera.nair@acme-enterprise.demo', 'Employee@2026')
    hr_headers = _login(api_client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    created = api_client.post(
        '/api/v1/assistant/conversations',
        json={'title': 'Arun Private Policy Chat'},
        headers=arun_headers,
    )
    assert created.status_code == 201
    conv_id = created.json()['id']

    # Meera & HR cannot read or delete Arun's conversation
    assert api_client.get(f'/api/v1/assistant/conversations/{conv_id}', headers=meera_headers).status_code in (403, 404)
    assert api_client.delete(f'/api/v1/assistant/conversations/{conv_id}', headers=meera_headers).status_code in (403, 404)
    assert api_client.get('/api/v1/assistant/conversations', headers=hr_headers).status_code == 403

    # Arun can delete own conversation and subsequent GET returns 404
    deleted = api_client.delete(f'/api/v1/assistant/conversations/{conv_id}', headers=arun_headers)
    assert deleted.status_code in (200, 204)
    assert api_client.get(f'/api/v1/assistant/conversations/{conv_id}', headers=arun_headers).status_code == 404
