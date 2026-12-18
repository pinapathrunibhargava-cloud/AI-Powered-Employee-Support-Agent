from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.employee import Employee
from tests.conftest import get_auth_headers


def test_predefined_employee_and_hr_login(client: TestClient, db_session: Session) -> None:
    emp_res = client.post(
        '/api/v1/auth/login',
        json={
            'email': 'arun.kumar@acme-enterprise.demo',
            'password': 'Employee@2026',
        },
    )
    assert emp_res.status_code == 200
    emp_data = emp_res.json()
    assert emp_data['tokenType'] == 'bearer'
    assert emp_data['accessToken']
    assert emp_data['user']['role'] == 'employee'
    assert emp_data['user']['employeeCode'] == 'EMP-1042'

    hr_res = client.post(
        '/api/v1/auth/login',
        json={
            'email': 'priya.sharma@acme-enterprise.demo',
            'password': 'HrAdmin@2026',
        },
    )
    assert hr_res.status_code == 200
    hr_data = hr_res.json()
    assert hr_data['user']['role'] == 'hr'
    assert hr_data['user']['employeeCode'] == 'HR-0208'

    # Verify stored password is a bcrypt hash, never plaintext
    stored = db_session.scalar(
        select(Employee).where(Employee.email == 'arun.kumar@acme-enterprise.demo')
    )
    assert stored is not None
    assert stored.password_hash != 'Employee@2026'
    assert stored.password_hash.startswith('$2')


def test_invalid_credentials_and_protected_me(client: TestClient) -> None:
    bad_pw = client.post(
        '/api/v1/auth/login',
        json={
            'email': 'arun.kumar@acme-enterprise.demo',
            'password': 'WrongPassword123',
        },
    )
    assert bad_pw.status_code == 401

    unauth_me = client.get('/api/v1/auth/me')
    assert unauth_me.status_code == 401

    headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    me_res = client.get('/api/v1/auth/me', headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()['email'] == 'arun.kumar@acme-enterprise.demo'
    assert me_res.json()['role'] == 'employee'


def test_no_public_registration_endpoint(client: TestClient) -> None:
    assert (
        client.post('/api/v1/auth/register', json={'email': 'x@y.com'}).status_code
        == 404
    )
    assert (
        client.post('/api/v1/auth/signup', json={'email': 'x@y.com'}).status_code == 404
    )
