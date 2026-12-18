from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from core.exceptions import AuthorizationError, BusinessRuleError, ResourceNotFoundError
from db.base import Base
from db.seed import seed_initial_data
from models.agent import PendingActionStatus, PendingAgentAction
from models.employee import Employee
from models.leave import LeaveRequest
from models.ticket import HRTicket
from services import agent_service
from services.agent_service import cancel_pending_action, confirm_pending_action
from services.agent_tools import prepare_write_action_draft
from stage4_support import (
    ScriptedGroqClient,
    get_employee_by_email,
    login_headers,
    snapshot_db_state,
    text_turn,
    tool_call_turn,
)


def test_read_only_tools_never_enter_confirmation_workflow(
    qa_client,
    qa_db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = snapshot_db_state(qa_db)
    monkeypatch.setattr(
        agent_service,
        'get_groq_chat_client',
        lambda: ScriptedGroqClient(
            [
                tool_call_turn('check_leave_balance', {}),
                text_turn('Remaining balance: 13 of 16 days.'),
            ]
        ),
    )
    emp_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    res = qa_client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'message': 'How much leave do I have?'},
    )
    assert res.status_code == 200
    assert res.json()['responseType'] == 'read_only_tool'
    assert res.json()['pendingActionId'] is None
    assert res.json()['confirmationDraft'] is None
    assert snapshot_db_state(qa_db)['action_count'] == before['action_count']


def test_write_draft_confirm_cancel_expiry_tamper_ownership_and_payload_immutability(
    qa_client,
    qa_db: Session,
) -> None:
    arun = get_employee_by_email(qa_db, 'arun.kumar@acme-enterprise.demo')
    meera_headers = login_headers(
        qa_client, 'meera.nair@acme-enterprise.demo', 'Employee@2026'
    )
    arun_headers = login_headers(
        qa_client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )

    # 1. Staging leave draft does not create LeaveRequest yet
    leave_draft = prepare_write_action_draft(
        qa_db,
        arun,
        'conv-wf-1',
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-08-12',
                'end_date': '2027-08-12',
                'reason': 'Confirmed workflow verification',
            }
        ),
    )
    assert leave_draft.action.employee_id == arun.id
    assert leave_draft.action.status == PendingActionStatus.PENDING
    assert (
        qa_db.scalar(
            select(LeaveRequest).where(
                LeaveRequest.reason == 'Confirmed workflow verification'
            )
        )
        is None
    )

    # 2. Cross-employee confirm & cancel rejected with 403
    assert (
        qa_client.post(
            '/api/v1/assistant/confirm',
            headers=meera_headers,
            json={'actionId': leave_draft.action.id, 'confirmed': True},
        ).status_code
        == 403
    )
    assert (
        qa_client.post(
            f'/api/v1/assistant/actions/{leave_draft.action.id}/cancel',
            headers=meera_headers,
        ).status_code
        == 403
    )

    # 3. Confirmation cannot alter originally approved payload details (422)
    assert (
        qa_client.post(
            '/api/v1/assistant/confirm',
            headers=arun_headers,
            json={
                'actionId': leave_draft.action.id,
                'confirmed': True,
                'startDate': '2027-09-01',
            },
        ).status_code
        == 422
    )

    # 4. Explicit confirmation executes once -> replay rejected (422)
    conf = qa_client.post(
        '/api/v1/assistant/confirm',
        headers=arun_headers,
        json={'actionId': leave_draft.action.id, 'confirmed': True},
    )
    assert conf.status_code == 200
    assert conf.json()['actionStatus'] == 'Executed'
    assert conf.json()['createdRecordId'].startswith('LR-')
    assert (
        qa_client.post(
            '/api/v1/assistant/confirm',
            headers=arun_headers,
            json={'actionId': leave_draft.action.id, 'confirmed': True},
        ).status_code
        == 422
    )

    # 5. Cancellation via confirmed=False prevents ticket creation -> replay blocked (422)
    tkt_draft = prepare_write_action_draft(
        qa_db,
        arun,
        'conv-wf-2',
        'create_hr_support_ticket',
        json.dumps(
            {
                'subject': 'Cancelled ticket check',
                'description': 'Should never create an HRTicket record.',
                'category': 'Payroll & Benefits',
                'priority': 'Medium',
            }
        ),
    )
    canc = qa_client.post(
        '/api/v1/assistant/confirm',
        headers=arun_headers,
        json={'actionId': tkt_draft.action.id, 'confirmed': False},
    )
    assert canc.status_code == 200
    assert canc.json()['actionStatus'] == 'Cancelled'
    assert (
        qa_db.scalar(
            select(HRTicket).where(HRTicket.subject == 'Cancelled ticket check')
        )
        is None
    )
    assert (
        qa_client.post(
            '/api/v1/assistant/confirm',
            headers=arun_headers,
            json={'actionId': tkt_draft.action.id, 'confirmed': True},
        ).status_code
        == 422
    )

    # 6. Expired draft cannot execute
    exp_draft = prepare_write_action_draft(
        qa_db,
        arun,
        None,
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-08-18',
                'end_date': '2027-08-18',
                'reason': 'Expiry guard check',
            }
        ),
    )
    exp_draft.action.expires_at = datetime.now(timezone.utc) - timedelta(minutes=2)
    qa_db.commit()
    exp_res = qa_client.post(
        '/api/v1/assistant/confirm',
        headers=arun_headers,
        json={'actionId': exp_draft.action.id, 'confirmed': True},
    )
    assert exp_res.status_code == 422
    qa_db.refresh(exp_draft.action)
    assert exp_draft.action.status == PendingActionStatus.EXPIRED

    # 7. Tampered payload fails HMAC verification and marks action Failed
    tamper_draft = prepare_write_action_draft(
        qa_db,
        arun,
        None,
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-08-20',
                'end_date': '2027-08-20',
                'reason': 'HMAC integrity check',
            }
        ),
    )
    payload = json.loads(tamper_draft.action.payload_json)
    payload['endDate'] = '2027-08-22'
    tamper_draft.action.payload_json = json.dumps(
        payload, sort_keys=True, separators=(',', ':')
    )
    qa_db.commit()
    tamper_res = qa_client.post(
        '/api/v1/assistant/confirm',
        headers=arun_headers,
        json={'actionId': tamper_draft.action.id, 'confirmed': True},
    )
    assert tamper_res.status_code == 422
    qa_db.refresh(tamper_draft.action)
    assert tamper_draft.action.status == PendingActionStatus.FAILED

    # 8. Unknown action ID rejected (404)
    assert (
        qa_client.post(
            '/api/v1/assistant/confirm',
            headers=arun_headers,
            json={'actionId': 'ACT-UNKNOWN9999', 'confirmed': True},
        ).status_code
        == 404
    )
    with pytest.raises(ResourceNotFoundError):
        cancel_pending_action(qa_db, arun, 'ACT-UNKNOWN9999')
    with pytest.raises(AuthorizationError):
        meera = get_employee_by_email(qa_db, 'meera.nair@acme-enterprise.demo')
        confirm_pending_action(qa_db, meera, leave_draft.action.id, True)


def test_concurrent_double_confirmation_creates_single_ticket_only(tmp_path, qa_isolated_env) -> None:
    db_file = tmp_path / 'qa_concurrent_ticket.db'
    engine = create_engine(
        f'sqlite:///{db_file}', connect_args={'check_same_thread': False}
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    seed_db = SessionLocal()
    seed_initial_data(seed_db)
    arun = get_employee_by_email(seed_db, 'arun.kumar@acme-enterprise.demo')
    initial_tickets = len(
        seed_db.scalars(select(HRTicket).where(HRTicket.employee_id == arun.id)).all()
    )
    draft = prepare_write_action_draft(
        seed_db,
        arun,
        'conv-race-tkt',
        'create_hr_support_ticket',
        json.dumps(
            {
                'subject': 'Double confirm race check',
                'description': 'Ensure atomic claim allows exactly one ticket creation.',
                'category': 'Payroll & Benefits',
                'priority': 'Low',
            }
        ),
    )
    action_id = draft.action.id
    arun_id = arun.id
    seed_db.close()

    def run_confirm() -> str:
        db = SessionLocal()
        try:
            emp = db.scalar(select(Employee).where(Employee.id == arun_id))
            assert emp is not None
            res = confirm_pending_action(db, emp, action_id, True)
            return f'OK:{res.created_record_id}'
        except BusinessRuleError as exc:
            return f'BLOCKED:{exc.message}'
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = [f.result() for f in [pool.submit(run_confirm), pool.submit(run_confirm)]]

    assert len([o for o in outcomes if o.startswith('OK:')]) == 1
    assert len([o for o in outcomes if o.startswith('BLOCKED:')]) == 1

    check_db = SessionLocal()
    final_tickets = len(
        check_db.scalars(select(HRTicket).where(HRTicket.employee_id == arun_id)).all()
    )
    check_db.close()
    assert final_tickets == initial_tickets + 1

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
