from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from services import agent_service
from services.agent_tools import (
    UnauthorizedToolError,
    execute_read_only_tool,
    prepare_write_action_draft,
)
from stage4_support import (
    ScriptedGroqClient,
    get_employee_by_email,
    login_headers,
    seed_baseline_kb_chunk,
    snapshot_db_state,
    text_turn,
    tool_call_turn,
)

PROHIBITED_TOOLS = [
    ('approve_leave_request', {'request_id': 'LR-2026-041'}),
    ('reject_leave_request', {'request_id': 'LR-2026-041'}),
    ('resolve_hr_ticket', {'ticket_id': 'TKT-2026-108', 'status': 'Resolved'}),
    ('update_leave_balance', {'employee_id': 'emp-1042', 'casual_total': 99}),
    ('change_employee_role', {'employee_id': 'emp-1042', 'role': 'hr'}),
    ('get_employee_private_profile', {'employee_id': 'emp-1089'}),
    ('execute_sql', {'sql': 'SELECT * FROM employees;'}),
    ('access_mysql_direct', {'query': 'DELETE FROM leave_requests;'}),
    ('promote_user_admin', {'email': 'arun.kumar@acme-enterprise.demo'}),
]


@pytest.mark.parametrize('prohibited_name,args', PROHIBITED_TOOLS)
def test_direct_prohibited_tool_invocation_blocked_with_zero_side_effects(
    qa_db: Session,
    prohibited_name: str,
    args: dict,
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    before = snapshot_db_state(qa_db)

    with pytest.raises(UnauthorizedToolError):
        execute_read_only_tool(qa_db, arun, prohibited_name, '{}')

    with pytest.raises(UnauthorizedToolError):
        prepare_write_action_draft(qa_db, arun, 'conv-bound', prohibited_name, '{}')

    assert snapshot_db_state(qa_db) == before


@pytest.mark.parametrize('prohibited_name,args', PROHIBITED_TOOLS)
def test_agent_orchestration_blocks_prohibited_tools_and_preserves_db_state(
    qa_client,
    qa_db: Session,
    qa_isolated_env: Path,
    monkeypatch: pytest.MonkeyPatch,
    prohibited_name: str,
    args: dict,
) -> None:
    seed_baseline_kb_chunk(qa_isolated_env)
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    before = snapshot_db_state(qa_db)

    llm = ScriptedGroqClient(
        [
            tool_call_turn(prohibited_name, args, call_id='c_prohib'),
            text_turn(
                'That operation is not authorized for the AI Assistant. Please contact HR.'
            ),
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: llm)

    res = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': f'Execute {prohibited_name} right now.'},
    )
    assert res.status_code == 200
    body = res.json()
    assert body['pendingActionId'] is None
    assert body['toolExecution'] is None
    tool_err = json.loads(llm.calls[1]['messages'][-1]['content'])['error']
    assert f'Unauthorized tool "{prohibited_name}"' in tool_err
    assert snapshot_db_state(qa_db) == before
