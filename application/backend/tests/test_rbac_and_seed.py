from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.seed import seed_initial_data
from models.employee import Employee
from models.leave import LeaveBalance, LeaveRequest
from models.ticket import HRTicket
from tests.conftest import get_auth_headers


def test_idempotent_seed_preserves_existing_records(db_session: Session) -> None:
    # Default 16-day entitlement structure check (8 + 5 + 3 = 16)
    rohan_balance = db_session.scalar(
        select(LeaveBalance).where(LeaveBalance.employee_id == 'emp-1114')
    )
    assert rohan_balance is not None
    assert rohan_balance.annual_total == 8
    assert rohan_balance.sick_total == 5
    assert rohan_balance.casual_total == 3
    assert rohan_balance.total_entitlement == 16

    # Mutate an employee's leave balance and ensure re-running seed does NOT reset it
    rohan_balance.casual_used = 2
    db_session.commit()

    second_summary = seed_initial_data(db_session)
    assert second_summary['employees_inserted'] == 0
    assert second_summary['balances_inserted'] == 0
    assert second_summary['leave_requests_inserted'] == 0
    assert second_summary['tickets_inserted'] == 0

    db_session.refresh(rohan_balance)
    assert rohan_balance.casual_used == 2
    assert db_session.scalar(select(func.count(Employee.id))) == 5
    assert db_session.scalar(select(func.count(LeaveRequest.id))) == 4
    assert db_session.scalar(select(func.count(HRTicket.id))) == 3


def test_role_based_access_restrictions(client: TestClient) -> None:
    emp_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # Employee cannot access HR-only endpoints
    assert client.get('/api/v1/hr/employees', headers=emp_headers).status_code == 403
    assert client.get('/api/v1/hr/leave-requests', headers=emp_headers).status_code == 403
    assert (
        client.patch(
            '/api/v1/hr/leave-requests/LR-2026-041',
            json={'status': 'Approved'},
            headers=emp_headers,
        ).status_code
        == 403
    )
    assert client.get('/api/v1/hr/tickets', headers=emp_headers).status_code == 403
    assert client.get('/api/v1/hr/knowledge-base/documents', headers=emp_headers).status_code == 403
    assert client.post('/api/v1/hr/knowledge-base/documents', headers=emp_headers).status_code == 403

    # HR cannot access employee-only self-service endpoints
    assert (
        client.get('/api/v1/employee/leave-balance', headers=hr_headers).status_code
        == 403
    )

    # Employee cannot access another employee's private leave request or ticket
    assert (
        client.get('/api/v1/employee/leave-requests/LR-2026-042', headers=emp_headers).status_code
        == 403
    )
    assert (
        client.get('/api/v1/employee/tickets/TKT-2026-112', headers=emp_headers).status_code
        == 403
    )


def test_hr_employees_directory_returns_seeded_records_and_enforces_rbac(
    client: TestClient,
) -> None:
    """DEF-UI-001: Verify HR employee directory endpoint returns safe EmployeeRecord items and blocks non-HR."""
    assert client.get('/api/v1/hr/employees').status_code == 401

    emp_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    assert client.get('/api/v1/hr/employees', headers=emp_headers).status_code == 403

    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )
    resp = client.get('/api/v1/hr/employees', headers=hr_headers)
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 5

    codes = {item['employeeCode'] for item in items}
    assert {'EMP-1042', 'EMP-1089', 'EMP-1114', 'HR-0208', 'HR-0215'} <= codes

    arun = next(item for item in items if item['employeeCode'] == 'EMP-1042')
    assert arun['name'] == 'Arun Kumar'
    assert arun['email'] == 'arun.kumar@acme-enterprise.demo'
    assert arun['leaveBalance']['totalEntitlement'] == 16
    assert 'passwordHash' not in arun
    assert 'password' not in arun
