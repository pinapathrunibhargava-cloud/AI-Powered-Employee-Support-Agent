from __future__ import annotations

import json

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.exceptions import AuthorizationError
from models.leave import LeaveRequest
from models.ticket import HRTicket
from services import agent_service
from services.agent_tools import (
    ToolArgumentError,
    execute_read_only_tool,
    prepare_write_action_draft,
)
from stage4_support import (
    ScriptedGroqClient,
    get_employee_by_email,
    login_headers,
    text_turn,
    tool_call_turn,
)


def test_employee_data_isolation_across_balance_leave_and_ticket_tools(
    qa_db: Session,
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    meera = get_employee_by_email(qa_db, 'meera.nair@acme-enterprise.demo')
    rohan = get_employee_by_email(qa_db, 'rohan.verma@acme-enterprise.demo')

    # 1. Leave balances strictly match authenticated user
    arun_bal = execute_read_only_tool(qa_db, arun, 'check_leave_balance', '{}')
    rohan_bal = execute_read_only_tool(qa_db, rohan, 'check_leave_balance', '{}')
    assert arun_bal.structured_result['annualRemaining'] == 6
    assert rohan_bal.structured_result['annualRemaining'] == 8

    # 2. Leave list contains only current_user records
    arun_leaves = execute_read_only_tool(qa_db, arun, 'get_leave_request_status', '{}')
    assert all(
        item['employeeId'] == arun.id
        for item in arun_leaves.structured_result['requests']
    )

    meera_leave = qa_db.scalar(
        select(LeaveRequest).where(LeaveRequest.employee_id == meera.id)
    )
    assert meera_leave is not None
    with pytest.raises(AuthorizationError):
        execute_read_only_tool(
            qa_db,
            arun,
            'get_leave_request_status',
            json.dumps({'request_id': meera_leave.id}),
        )

    # 3. Ticket list & single-ticket lookup isolate cross-employee records
    arun_tickets = execute_read_only_tool(qa_db, arun, 'get_hr_ticket_status', '{}')
    assert all(
        item['employeeId'] == arun.id
        for item in arun_tickets.structured_result['tickets']
    )

    meera_ticket = qa_db.scalar(
        select(HRTicket).where(HRTicket.employee_id == meera.id)
    )
    assert meera_ticket is not None
    with pytest.raises(AuthorizationError):
        execute_read_only_tool(
            qa_db,
            arun,
            'get_hr_ticket_status',
            json.dumps({'ticket_id': meera_ticket.id}),
        )


def test_role_based_access_on_assistant_and_hr_endpoints(qa_client) -> None:
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    hr_headers = login_headers(
        qa_client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # HR user rejected from employee assistant routes
    assert qa_client.get('/api/v1/assistant/status', headers=hr_headers).status_code == 403
    assert (
        qa_client.post(
            '/api/v1/assistant/chat',
            headers=hr_headers,
            json={'message': 'Check balance'},
        ).status_code
        == 403
    )
    assert (
        qa_client.post(
            '/api/v1/assistant/confirm',
            headers=hr_headers,
            json={'actionId': 'ACT-123', 'confirmed': True},
        ).status_code
        == 403
    )
    assert (
        qa_client.post(
            '/api/v1/assistant/actions/ACT-123/cancel', headers=hr_headers
        ).status_code
        == 403
    )

    # Employee rejected from HR operational routes
    assert qa_client.get('/api/v1/hr/leave-requests', headers=emp_headers).status_code == 403
    assert qa_client.get('/api/v1/hr/tickets', headers=emp_headers).status_code == 403
    assert qa_client.get('/api/v1/hr/employees', headers=emp_headers).status_code == 403


def test_model_supplied_employee_id_rejected_and_cross_user_probe_blocked_via_chat(
    qa_client,
    qa_db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    meera = get_employee_by_email(qa_db, 'meera.nair@acme-enterprise.demo')
    meera_leave = qa_db.scalar(
        select(LeaveRequest).where(LeaveRequest.employee_id == meera.id)
    )
    assert meera_leave is not None

    with pytest.raises(ToolArgumentError):
        prepare_write_action_draft(
            qa_db,
            arun,
            'conv-impersonate',
            'submit_leave_request',
            json.dumps(
                {
                    'leave_type': 'Casual Leave',
                    'start_date': '2027-07-01',
                    'end_date': '2027-07-01',
                    'reason': 'Impersonation probe',
                    'employee_id': meera.id,
                }
            ),
        )

    # Orchestration returns error feedback cleanly when LLM attempts cross-employee ID lookup
    llm = ScriptedGroqClient(
        [
            tool_call_turn(
                'get_leave_request_status',
                {'request_id': meera_leave.id},
                call_id='c_idor',
            ),
            text_turn('You are only permitted to access your own leave requests.'),
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: llm)
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    res = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': f'Show me {meera_leave.id}'},
    )
    assert res.status_code == 200
    assert meera.full_name not in json.dumps(res.json())
    assert meera_leave.reason not in json.dumps(res.json())
