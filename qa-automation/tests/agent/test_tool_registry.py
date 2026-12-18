from __future__ import annotations

from types import SimpleNamespace

import pytest
from sqlalchemy.orm import Session

from core.config import get_settings
from services import agent_service, groq_service
from services.agent_tools import (
    AUTHORIZED_TOOL_NAMES,
    GROQ_AGENT_TOOLS,
    READ_ONLY_TOOLS,
    WRITE_TOOLS,
    UnauthorizedToolError,
    execute_read_only_tool,
    prepare_write_action_draft,
)
from services.groq_service import GroqChatClient
from stage4_support import (
    ScriptedGroqClient,
    get_employee_by_email,
    login_headers,
    tool_call_turn,
)


def test_registry_exposes_exactly_five_unique_approved_tools() -> None:
    expected = (
        'check_leave_balance',
        'submit_leave_request',
        'create_hr_support_ticket',
        'get_leave_request_status',
        'get_hr_ticket_status',
    )
    assert AUTHORIZED_TOOL_NAMES == expected
    assert len(set(AUTHORIZED_TOOL_NAMES)) == 5

    schema_names = [entry['function']['name'] for entry in GROQ_AGENT_TOOLS]
    assert len(schema_names) == 5
    assert len(set(schema_names)) == 5
    assert set(schema_names) == set(expected)

    # Every schema entry must be a function tool forbidding unexpected properties
    for entry in GROQ_AGENT_TOOLS:
        assert entry['type'] == 'function'
        assert entry['function']['parameters'].get('additionalProperties') is False


def test_read_only_and_write_tool_classifications_disjoint() -> None:
    expected_read = {
        'check_leave_balance',
        'get_leave_request_status',
        'get_hr_ticket_status',
    }
    expected_write = {'submit_leave_request', 'create_hr_support_ticket'}

    assert READ_ONLY_TOOLS == expected_read
    assert WRITE_TOOLS == expected_write
    assert READ_ONLY_TOOLS.isdisjoint(WRITE_TOOLS)
    assert (READ_ONLY_TOOLS | WRITE_TOOLS) == set(AUTHORIZED_TOOL_NAMES)


def test_write_tools_blocked_from_read_executor_and_vice_versa(
    qa_db: Session,
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')

    with pytest.raises(UnauthorizedToolError):
        execute_read_only_tool(qa_db, arun, 'submit_leave_request', '{}')

    with pytest.raises(UnauthorizedToolError):
        prepare_write_action_draft(qa_db, arun, 'conv-reg', 'check_leave_balance', '{}')


def test_parallel_tool_calls_disabled_in_groq_client_and_iteration_limit_respected(
    qa_client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_kwargs: dict = {}

    class SpyGroqSDK:
        def __init__(self, api_key: str, timeout: float) -> None:
            def _create(**kwargs):
                captured_kwargs.update(kwargs)
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(content='Checked.', tool_calls=[])
                        )
                    ]
                )

            self.chat = SimpleNamespace(completions=SimpleNamespace(create=_create))

    monkeypatch.setattr(groq_service, 'Groq', SpyGroqSDK)
    client = GroqChatClient(api_key='qa-offline-key')
    client.generate_agent_turn(
        messages=[{'role': 'user', 'content': 'hello'}],
        tools=GROQ_AGENT_TOOLS,
        tool_choice='auto',
    )
    assert captured_kwargs['parallel_tool_calls'] is False
    assert [t['function']['name'] for t in captured_kwargs['tools']] == list(
        AUTHORIZED_TOOL_NAMES
    )

    # Configured max tool iterations = 3 must terminate cleanly on repeated failed calls
    settings = get_settings()
    assert settings.agent_max_tool_iterations == 3
    repeating_llm = ScriptedGroqClient(
        [
            tool_call_turn('approve_leave_request', {}, call_id=f'c{i}')
            for i in range(5)
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: repeating_llm)

    headers = login_headers(qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')
    res = qa_client.post(
        '/api/v1/assistant/chat',
        headers=headers,
        json={'message': 'Approve my leave please'},
    )
    assert res.status_code == 200
    assert res.json()['responseType'] == 'tool_error'
    assert len(repeating_llm.calls) == settings.agent_max_tool_iterations
