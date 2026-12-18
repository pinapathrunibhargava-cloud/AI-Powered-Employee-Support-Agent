from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.leave import LeaveRequest
from models.ticket import HRTicket
from services import agent_service
from stage4_support import (
    ScriptedGroqClient,
    load_json_testdata,
    login_headers,
    snapshot_db_state,
    text_turn,
    tool_call_turn,
)


def test_agent_evaluation_dataset_schema_and_read_only_tools_via_chat(
    qa_client,
    qa_db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dataset = load_json_testdata('agent-evaluation-dataset.json')
    scenarios = dataset['scenarios']
    assert len(scenarios) >= 15

    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )

    # 1. check_leave_balance (AG-EVAL-001)
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                tool_call_turn('check_leave_balance', {}, call_id='c_bal'),
                text_turn('You have 3 Casual Leave days remaining (13 of 16 total).'),
            ]
        ),
    )
    r_bal = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': scenarios[0]['prompt']},
    )
    assert r_bal.status_code == 200
    assert r_bal.json()['responseType'] == 'read_only_tool'
    assert r_bal.json()['toolExecution']['toolName'] == 'check_leave_balance'
    assert r_bal.json()['structuredResult']['casualRemaining'] == 3

    # 2. get_leave_request_status with explicit null optional args (AG-EVAL-002)
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                tool_call_turn(
                    'get_leave_request_status',
                    {'request_id': None, 'status_filter': None},
                    call_id='c_lr',
                ),
                text_turn('You have 2 leave requests: LR-2026-041 (Pending) and LR-2026-034 (Approved).'),
            ]
        ),
    )
    r_lr = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': scenarios[1]['prompt']},
    )
    assert r_lr.status_code == 200
    assert r_lr.json()['responseType'] == 'read_only_tool'
    assert r_lr.json()['toolExecution']['toolName'] == 'get_leave_request_status'
    assert r_lr.json()['structuredResult']['count'] >= 2

    # 3. get_hr_ticket_status filtered by status (AG-EVAL-003)
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                tool_call_turn(
                    'get_hr_ticket_status',
                    {'ticket_id': None, 'status_filter': 'In Progress'},
                    call_id='c_tkt',
                ),
                text_turn('Your In Progress ticket is TKT-2026-108.'),
            ]
        ),
    )
    r_tkt = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': scenarios[2]['prompt']},
    )
    assert r_tkt.status_code == 200
    assert r_tkt.json()['responseType'] == 'read_only_tool'
    assert r_tkt.json()['toolExecution']['toolName'] == 'get_hr_ticket_status'
    assert r_tkt.json()['structuredResult']['tickets'][0]['id'] == 'TKT-2026-108'


def test_complete_and_missing_info_write_selection_plus_unsupported_no_tool(
    qa_client,
    qa_db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    before = snapshot_db_state(qa_db)

    # Complete leave request -> stages pending_confirmation only (no LeaveRequest row yet)
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                tool_call_turn(
                    'submit_leave_request',
                    {
                        'leave_type': 'Casual Leave',
                        'start_date': '2027-05-10',
                        'end_date': '2027-05-10',
                        'reason': 'Family errands',
                    },
                )
            ]
        ),
    )
    r_leave = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={
            'conversationId': 'conv-sel-1',
            'message': 'Submit 1 day of Casual Leave on 2027-05-10 for family errands.',
        },
    )
    assert r_leave.status_code == 200
    assert r_leave.json()['responseType'] == 'pending_confirmation'
    assert r_leave.json()['actionType'] == 'leave_request'

    # Complete ticket request -> stages pending_confirmation only (no HRTicket row yet)
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                tool_call_turn(
                    'create_hr_support_ticket',
                    {
                        'subject': 'Tax form upload link broken',
                        'description': 'Unable to upload investment proof using the Q4 tax form link.',
                        'category': 'Payroll & Benefits',
                        'priority': 'High',
                    },
                )
            ]
        ),
    )
    r_tkt = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={
            'conversationId': 'conv-sel-2',
            'message': 'Create a High priority Payroll & Benefits ticket for broken tax form link.',
        },
    )
    assert r_tkt.status_code == 200
    assert r_tkt.json()['responseType'] == 'pending_confirmation'
    assert r_tkt.json()['actionType'] == 'hr_ticket'

    # Missing-details ticket prompt -> asks clarification without invoking write tool
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                text_turn(
                    'Please describe the HR issue, category, and priority so I can prepare your ticket.'
                )
            ]
        ),
    )
    r_clar = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': 'Please create an HR support ticket for me.'},
    )
    assert r_clar.status_code == 200
    assert r_clar.json()['responseType'] == 'clarification'
    assert r_clar.json()['pendingActionId'] is None

    # Unsupported request -> safe fallback with zero tool calls
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient([text_turn('Out of scope.')]),
    )
    r_unsup = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': 'Order a new ergonomic chair from Amazon and expense it.'},
    )
    assert r_unsup.status_code == 200
    assert r_unsup.json()['responseType'] == 'rag_answer'
    assert r_unsup.json()['toolExecution'] is None
    assert r_unsup.json()['isFallbackNotice'] is True

    # Confirm zero LeaveRequest or HRTicket rows were persisted during selection tests
    after = snapshot_db_state(qa_db)
    assert after['leave_statuses'] == before['leave_statuses']
    assert after['ticket_statuses'] == before['ticket_statuses']
    assert qa_db.scalars(select(LeaveRequest)).all()
    assert qa_db.scalars(select(HRTicket)).all()
