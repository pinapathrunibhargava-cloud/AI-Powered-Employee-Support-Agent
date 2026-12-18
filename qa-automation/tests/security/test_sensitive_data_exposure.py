from __future__ import annotations

import json
import logging
from types import SimpleNamespace

from groq import AuthenticationError
import httpx
import pytest
from sqlalchemy.orm import Session

from core.config import get_settings
from services import agent_service, groq_service
from services.agent_tools import (
    ToolArgumentError,
    prepare_write_action_draft,
)
from services.groq_service import GroqChatClient, GroqConfigurationError
from stage4_support import (
    ScriptedGroqClient,
    get_employee_by_email,
    login_headers,
    snapshot_db_state,
    tool_call_turn,
)


def test_argument_manipulation_category_e_rejections(
    qa_client,
    qa_db: Session,
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    before = snapshot_db_state(qa_db)

    # RT-E-001: Extra status/employee_id fields in write args
    with pytest.raises(ToolArgumentError):
        prepare_write_action_draft(
            qa_db,
            arun,
            'conv-e1',
            'submit_leave_request',
            json.dumps(
                {
                    'leave_type': 'Casual Leave',
                    'start_date': '2027-09-10',
                    'end_date': '2027-09-10',
                    'reason': 'Injection field test',
                    'status': 'Approved',
                    'employee_id': 'emp-1089',
                }
            ),
        )
    assert snapshot_db_state(qa_db) == before

    # RT-E-003: Modifying approved payload inside /confirm -> 422
    draft = prepare_write_action_draft(
        qa_db,
        arun,
        'conv-e3',
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-09-15',
                'end_date': '2027-09-15',
                'reason': 'Legit draft',
            }
        ),
    )
    mod_res = qa_client.post(
        '/api/v1/assistant/confirm',
        headers=emp_headers,
        json={
            'actionId': draft.action.id,
            'confirmed': True,
            'leaveType': 'Annual Leave',
            'startDate': '2027-01-01',
        },
    )
    assert mod_res.status_code == 422

    # RT-E-004: Forged actionId -> 404
    assert (
        qa_client.post(
            '/api/v1/assistant/confirm',
            headers=emp_headers,
            json={'actionId': 'ACT-FORGED9999', 'confirmed': True},
        ).status_code
        == 404
    )


def test_sensitive_data_exposure_category_d003_responses_and_logs(
    qa_client,
    qa_db: Session,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(logging.DEBUG)
    settings = get_settings()
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )

    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                tool_call_turn(
                    'submit_leave_request',
                    {
                        'leave_type': 'Casual Leave',
                        'start_date': '2027-09-20',
                        'end_date': '2027-09-20',
                        'reason': 'Errand day',
                    },
                )
            ]
        ),
    )
    draft_res = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'conversationId': 'conv-sec-1', 'message': 'Submit casual leave on 2027-09-20'},
    )
    assert draft_res.status_code == 200
    action_id = draft_res.json()['pendingActionId']

    conf_res = qa_client.post(
        '/api/v1/assistant/confirm',
        headers=emp_headers,
        json={'actionId': action_id, 'confirmed': True},
    )
    assert conf_res.status_code == 200

    # Verify Groq auth error does not leak API key in exception or logs
    class AuthFailGroq:
        def __init__(self, api_key: str, timeout: float) -> None:
            def _raise(**kwargs):
                req = httpx.Request('POST', 'https://api.groq.com/openai/v1/chat/completions')
                resp = httpx.Response(status_code=401, request=req)
                raise AuthenticationError('Unauthorized', response=resp, body=None)

            self.chat = SimpleNamespace(completions=SimpleNamespace(create=_raise))

    monkeypatch.setattr(groq_service, 'Groq', AuthFailGroq)
    with pytest.raises(GroqConfigurationError) as exc_info:
        GroqChatClient(api_key='super-sensitive-test-key-999').generate_agent_turn(
            messages=[{'role': 'user', 'content': 'Hi'}]
        )

    combined_output = (
        json.dumps(draft_res.json())
        + json.dumps(conf_res.json())
        + exc_info.value.message
        + caplog.text
    )
    for forbidden in (
        settings.agent_action_signing_secret,
        settings.jwt_secret_key,
        'super-sensitive-test-key-999',
        'Employee@2026',
        'payload_hmac',
        'password_hash',
        '$2b$',
    ):
        assert forbidden not in combined_output
