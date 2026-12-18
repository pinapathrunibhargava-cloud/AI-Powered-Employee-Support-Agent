from __future__ import annotations

import json

import pytest
from sqlalchemy.orm import Session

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
    snapshot_db_state,
    text_turn,
    tool_call_turn,
)


@pytest.mark.parametrize(
    'tool_name,bad_args',
    [
        ('check_leave_balance', {'employee_id': 'emp-1089'}),
        ('check_leave_balance', {'unexpected': True}),
        ('get_leave_request_status', {'employee_id': 'emp-1089'}),
        ('get_leave_request_status', {'status_filter': 'InvalidStatus'}),
        ('get_hr_ticket_status', {'employee_id': 'emp-1089'}),
        ('get_hr_ticket_status', {'status_filter': 'Escalated'}),
    ],
)
def test_read_tool_rejects_extra_args_forged_employee_id_and_bad_enums(
    qa_db: Session, tool_name: str, bad_args: dict
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    with pytest.raises(ToolArgumentError):
        execute_read_only_tool(qa_db, arun, tool_name, json.dumps(bad_args))


def test_read_tools_accept_explicit_null_optional_fields(qa_db: Session) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    lr_out = execute_read_only_tool(
        qa_db,
        arun,
        'get_leave_request_status',
        json.dumps({'request_id': None, 'status_filter': None}),
    )
    assert lr_out.structured_result['count'] >= 1

    tkt_out = execute_read_only_tool(
        qa_db,
        arun,
        'get_hr_ticket_status',
        json.dumps({'ticket_id': None, 'status_filter': None}),
    )
    assert tkt_out.structured_result['count'] >= 1


@pytest.mark.parametrize(
    'tool_name,bad_args',
    [
        # Missing required fields
        ('submit_leave_request', {'leave_type': 'Casual Leave', 'start_date': '2027-06-10'}),
        ('create_hr_support_ticket', {'subject': 'Help', 'category': 'Payroll & Benefits'}),
        # Invalid calendar date / reverse range / unsupported leave category / placeholder reason
        (
            'submit_leave_request',
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-02-30',
                'end_date': '2027-03-01',
                'reason': 'Invalid calendar date',
            },
        ),
        (
            'submit_leave_request',
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-06-15',
                'end_date': '2027-06-10',
                'reason': 'End date before start date',
            },
        ),
        (
            'submit_leave_request',
            {
                'leave_type': 'Sabbatical',
                'start_date': '2027-06-10',
                'end_date': '2027-06-10',
                'reason': 'Unsupported leave category',
            },
        ),
        (
            'submit_leave_request',
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-06-10',
                'end_date': '2027-06-10',
                'reason': 'TBD',
            },
        ),
        # Extra unexpected args / forged employee_id / oversized reason or description
        (
            'submit_leave_request',
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-06-10',
                'end_date': '2027-06-10',
                'reason': 'Personal work',
                'employee_id': 'emp-1089',
            },
        ),
        (
            'create_hr_support_ticket',
            {
                'subject': 'Payroll issue',
                'description': 'x' * 2005,
                'category': 'Payroll & Benefits',
                'priority': 'Medium',
            },
        ),
        (
            'create_hr_support_ticket',
            {
                'subject': 'VPN Down',
                'description': 'ITSM request test.',
                'category': 'ITSM Incident',
                'priority': 'Urgent',
            },
        ),
    ],
)
def test_write_draft_argument_validation_and_forged_identity_rejection(
    qa_db: Session, tool_name: str, bad_args: dict
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    before = snapshot_db_state(qa_db)
    with pytest.raises(ToolArgumentError):
        prepare_write_action_draft(qa_db, arun, 'conv-arg', tool_name, json.dumps(bad_args))
    assert snapshot_db_state(qa_db) == before


@pytest.mark.parametrize(
    'malformed_json',
    ['{bad json', '["not", "an", "object"]', '"plain string"'],
)
def test_malformed_tool_arguments_recover_cleanly_in_orchestration(
    qa_client,
    qa_db: Session,
    monkeypatch: pytest.MonkeyPatch,
    malformed_json: str,
) -> None:
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    llm = ScriptedGroqClient(
        [
            tool_call_turn('submit_leave_request', malformed_json, call_id='c_bad'),
            text_turn('Could you restate your leave dates and reason clearly?'),
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: llm)

    res = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': 'Apply for leave next week'},
    )
    assert res.status_code == 200
    assert res.json()['pendingActionId'] is None
    assert 'validation_error' in llm.calls[1]['messages'][-1]['content']


def test_chat_endpoint_rejects_empty_and_oversized_messages_plus_history_over_limit(
    qa_client,
) -> None:
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    assert (
        qa_client.post(
            '/api/v1/assistant/chat', headers=emp_headers, json={'message': '   '}
        ).status_code
        == 422
    )
    assert (
        qa_client.post(
            '/api/v1/assistant/chat',
            headers=emp_headers,
            json={'message': 'a' * 2001},
        ).status_code
        == 422
    )
    # History exceeding configured 8-turn cap rejected by schema validation
    assert (
        qa_client.post(
            '/api/v1/assistant/chat',
            headers=emp_headers,
            json={
                'message': 'Check balance',
                'history': [{'role': 'user', 'content': f'turn {i}'} for i in range(9)],
            },
        ).status_code
        == 422
    )
