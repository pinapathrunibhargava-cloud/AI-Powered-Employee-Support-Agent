from fastapi.testclient import TestClient

from tests.conftest import get_auth_headers


def test_employee_leave_submission_and_hr_approval_updates_balance(
    client: TestClient,
) -> None:
    emp_headers = get_auth_headers(
        client, 'rohan.verma@acme-enterprise.demo', 'Employee@2026'
    )
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # Check initial balance (8 Annual, 5 Sick, 3 Casual = 16 total)
    bal_before = client.get('/api/v1/employee/leave-balance', headers=emp_headers)
    assert bal_before.status_code == 200
    assert bal_before.json()['totalEntitlement'] == 16
    assert bal_before.json()['annualRemaining'] == 8

    # Invalid date range rejected
    bad_dates = client.post(
        '/api/v1/employee/leave-requests',
        headers=emp_headers,
        json={
            'leaveType': 'Annual Leave',
            'startDate': '2026-12-26',
            'endDate': '2026-12-24',
            'reason': 'Invalid dates test',
        },
    )
    assert bad_dates.status_code == 422

    # Valid submission creates Pending request
    create_res = client.post(
        '/api/v1/employee/leave-requests',
        headers=emp_headers,
        json={
            'leaveType': 'Annual Leave',
            'startDate': '2026-12-24',
            'endDate': '2026-12-25',
            'reason': 'Year-end holiday travel',
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created['status'] == 'Pending'
    assert created['days'] == 2
    request_id = created['id']

    # HR approves request
    approve_res = client.patch(
        f'/api/v1/hr/leave-requests/{request_id}',
        headers=hr_headers,
        json={'status': 'Approved', 'decisionNote': 'Approved by HR.'},
    )
    assert approve_res.status_code == 200
    approved = approve_res.json()
    assert approved['status'] == 'Approved'
    assert approved['reviewedBy'] == 'Priya Sharma'
    assert approved['employeeCode'] == 'EMP-1114'

    # Balance reflects deducted 2 days
    bal_after = client.get('/api/v1/employee/leave-balance', headers=emp_headers)
    assert bal_after.status_code == 200
    assert bal_after.json()['annualUsed'] == 2
    assert bal_after.json()['annualRemaining'] == 6

    # Re-deciding an already approved request is blocked
    second_decision = client.patch(
        f'/api/v1/hr/leave-requests/{request_id}',
        headers=hr_headers,
        json={'status': 'Rejected'},
    )
    assert second_decision.status_code == 422

    # Rejection does not deduct employee leave balance
    rej_create = client.post(
        '/api/v1/employee/leave-requests',
        headers=emp_headers,
        json={
            'leaveType': 'Casual Leave',
            'startDate': '2026-12-28',
            'endDate': '2026-12-28',
            'reason': 'Errand day',
        },
    )
    assert rej_create.status_code == 201
    rej_id = rej_create.json()['id']

    rej_res = client.patch(
        f'/api/v1/hr/leave-requests/{rej_id}',
        headers=hr_headers,
        json={'status': 'Rejected', 'decisionNote': 'Year-end freeze.'},
    )
    assert rej_res.status_code == 200
    assert rej_res.json()['status'] == 'Rejected'
    bal_after_rej = client.get('/api/v1/employee/leave-balance', headers=emp_headers)
    assert bal_after_rej.json()['casualRemaining'] == 3


def test_ticket_lifecycle_and_phase3_placeholders(client: TestClient) -> None:
    emp_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # Employee creates ticket
    create_res = client.post(
        '/api/v1/employee/tickets',
        headers=emp_headers,
        json={
            'category': 'Payroll & Benefits',
            'subject': 'Tax declaration portal clarification',
            'description': 'Need clarification on submitting investment proofs for FY 2026.',
            'priority': 'Medium',
        },
    )
    assert create_res.status_code == 201
    ticket_id = create_res.json()['id']
    assert create_res.json()['status'] == 'Open'

    # HR updates ticket status and adds resolution comment
    update_res = client.patch(
        f'/api/v1/hr/tickets/{ticket_id}',
        headers=hr_headers,
        json={
            'status': 'Resolved',
            'resolutionComment': 'Investment proof portal window opens Jan 5; guide sent.',
        },
    )
    assert update_res.status_code == 200
    assert update_res.json()['status'] == 'Resolved'
    assert update_res.json()['assignedTo'] == 'Priya Sharma'

    # Employee sees updated status and comment audit trail
    comments_res = client.get(
        f'/api/v1/employee/tickets/{ticket_id}/comments',
        headers=emp_headers,
    )
    assert comments_res.status_code == 200
    assert len(comments_res.json()) == 1
    assert comments_res.json()[0]['isResolution'] is True

    # Phase 4A KB, Phase 5B Assistant /chat & /confirm, and persistent /conversations are enabled
    assert (
        client.get('/api/v1/hr/knowledge-base/documents', headers=hr_headers).status_code == 200
    )
    assert (
        client.get('/api/v1/assistant/conversations', headers=emp_headers).status_code == 200
    )
