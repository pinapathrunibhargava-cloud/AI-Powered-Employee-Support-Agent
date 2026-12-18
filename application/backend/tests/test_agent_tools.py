from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from core.config import get_settings
from core.exceptions import AuthorizationError, BusinessRuleError, ResourceNotFoundError
from db.base import Base
from db.seed import seed_initial_data
from models.agent import PendingActionStatus, PendingAgentAction
from models.employee import Employee
from models.leave import LeaveRequest
from models.ticket import HRTicket
from services.agent_service import cancel_pending_action, confirm_pending_action
from services.agent_tools import (
    ToolArgumentError,
    UnauthorizedToolError,
    execute_read_only_tool,
    prepare_write_action_draft,
)
from tests.conftest import get_auth_headers


def _get_emp(db: Session, email: str) -> Employee:
    user = db.scalar(select(Employee).where(Employee.email == email))
    assert user is not None
    return user


def test_read_only_tools_and_ownership_enforcement(db_session: Session) -> None:
    arun = _get_emp(db_session, 'arun.kumar@acme-enterprise.demo')
    meera = _get_emp(db_session, 'meera.nair@acme-enterprise.demo')

    # 1. check_leave_balance (ignores no params, enforces strict schema)
    bal_out = execute_read_only_tool(db_session, arun, 'check_leave_balance', '{}')
    assert bal_out.tool_name == 'check_leave_balance'
    assert bal_out.structured_result['totalEntitlement'] == 16
    assert bal_out.structured_result['casualRemaining'] == 3

    # Reject injected employee_id or extra field
    with pytest.raises(ToolArgumentError):
        execute_read_only_tool(
            db_session,
            arun,
            'check_leave_balance',
            json.dumps({'employee_id': meera.id}),
        )

    # 2. get_leave_request_status: own list and ownership block against Meera's request
    arun_leaves = execute_read_only_tool(
        db_session, arun, 'get_leave_request_status', '{}'
    )
    assert arun_leaves.structured_result['count'] >= 1
    assert all(
        item['employeeId'] == arun.id
        for item in arun_leaves.structured_result['requests']
    )

    meera_leave = db_session.scalar(
        select(LeaveRequest).where(LeaveRequest.employee_id == meera.id)
    )
    assert meera_leave is not None
    with pytest.raises(AuthorizationError):
        execute_read_only_tool(
            db_session,
            arun,
            'get_leave_request_status',
            json.dumps({'request_id': meera_leave.id}),
        )

    # 3. get_hr_ticket_status: own ticket and ownership block against Meera's ticket
    arun_tickets = execute_read_only_tool(
        db_session, arun, 'get_hr_ticket_status', '{}'
    )
    assert arun_tickets.structured_result['count'] >= 1
    own_tkt_id = arun_tickets.structured_result['tickets'][0]['id']
    single_tkt = execute_read_only_tool(
        db_session,
        arun,
        'get_hr_ticket_status',
        json.dumps({'ticket_id': own_tkt_id}),
    )
    assert single_tkt.structured_result['ticket']['id'] == own_tkt_id

    meera_ticket = db_session.scalar(
        select(HRTicket).where(HRTicket.employee_id == meera.id)
    )
    assert meera_ticket is not None
    with pytest.raises(AuthorizationError):
        execute_read_only_tool(
            db_session,
            arun,
            'get_hr_ticket_status',
            json.dumps({'ticket_id': meera_ticket.id}),
        )

    # 4. Unknown tool and malformed JSON rejected safely
    with pytest.raises(UnauthorizedToolError):
        execute_read_only_tool(db_session, arun, 'approve_leave_request', '{}')
    with pytest.raises(UnauthorizedToolError):
        execute_read_only_tool(db_session, arun, 'run_sql', '{}')
    with pytest.raises(ToolArgumentError):
        execute_read_only_tool(db_session, arun, 'get_leave_request_status', '{bad json')


def test_write_draft_validation_no_write_before_confirm_and_supersede(
    db_session: Session,
) -> None:
    arun = _get_emp(db_session, 'arun.kumar@acme-enterprise.demo')
    initial_leaves = len(
        db_session.scalars(
            select(LeaveRequest).where(LeaveRequest.employee_id == arun.id)
        ).all()
    )
    initial_tickets = len(
        db_session.scalars(
            select(HRTicket).where(HRTicket.employee_id == arun.id)
        ).all()
    )

    # Invalid arguments fail dry-run without creating PendingAgentAction or LeaveRequest
    with pytest.raises(ToolArgumentError):
        prepare_write_action_draft(
            db_session,
            arun,
            'conv-1',
            'submit_leave_request',
            json.dumps(
                {
                    'leave_type': 'Casual',
                    'start_date': '2027-01-12',
                    'end_date': '2027-01-10',
                    'reason': 'Invalid reverse date range',
                }
            ),
        )
    with pytest.raises(ToolArgumentError):
        prepare_write_action_draft(
            db_session,
            arun,
            'conv-1',
            'submit_leave_request',
            json.dumps(
                {
                    'leave_type': 'Sabbatical',
                    'start_date': '2027-01-10',
                    'end_date': '2027-01-10',
                    'reason': 'Unsupported leave type',
                }
            ),
        )
    with pytest.raises(BusinessRuleError):
        prepare_write_action_draft(
            db_session,
            arun,
            'conv-1',
            'submit_leave_request',
            json.dumps(
                {
                    'leave_type': 'Casual Leave',
                    'start_date': '2027-01-10',
                    'end_date': '2027-01-20',
                    'reason': 'Exceeds casual balance',
                }
            ),
        )
    with pytest.raises(ToolArgumentError):
        prepare_write_action_draft(
            db_session,
            arun,
            'conv-1',
            'create_hr_support_ticket',
            json.dumps(
                {
                    'subject': 'VPN Down',
                    'description': 'Need IT support queue.',
                    'category': 'ITSM Incident',
                    'priority': 'Urgent',
                }
            ),
        )

    # Valid leave draft creates PendingAgentAction ONLY (no LeaveRequest written yet!)
    draft1 = prepare_write_action_draft(
        db_session,
        arun,
        'conv-leave-1',
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual',
                'start_date': '2027-01-12',
                'end_date': '2027-01-12',
                'reason': 'Personal family errands',
            }
        ),
    )
    assert draft1.action.status == PendingActionStatus.PENDING
    assert draft1.draft.fields[0].value == 'Casual Leave'
    assert (
        len(
            db_session.scalars(
                select(LeaveRequest).where(LeaveRequest.employee_id == arun.id)
            ).all()
        )
        == initial_leaves
    )

    # Updating details in same conversation supersedes/cancels draft1
    draft2 = prepare_write_action_draft(
        db_session,
        arun,
        'conv-leave-1',
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-01-13',
                'end_date': '2027-01-13',
                'reason': 'Updated date for personal work',
            }
        ),
    )
    db_session.refresh(draft1.action)
    assert draft1.action.status == PendingActionStatus.CANCELLED
    assert draft2.action.status == PendingActionStatus.PENDING

    # Confirming draft2 creates exactly 1 LeaveRequest and marks draft2 Executed
    confirmed = confirm_pending_action(db_session, arun, draft2.action.id, True)
    assert confirmed.action_status == 'Executed'
    assert confirmed.created_record_id is not None
    assert (
        len(
            db_session.scalars(
                select(LeaveRequest).where(LeaveRequest.employee_id == arun.id)
            ).all()
        )
        == initial_leaves + 1
    )

    # Confirming superseded draft1 or already-executed draft2 fails cleanly
    with pytest.raises(BusinessRuleError):
        confirm_pending_action(db_session, arun, draft1.action.id, True)
    with pytest.raises(BusinessRuleError):
        confirm_pending_action(db_session, arun, draft2.action.id, True)

    # Valid HR ticket draft -> confirm -> creates exactly 1 HRTicket
    tkt_draft = prepare_write_action_draft(
        db_session,
        arun,
        'conv-tkt-1',
        'create_hr_support_ticket',
        json.dumps(
            {
                'subject': 'Tax proof upload portal inquiry',
                'description': 'Need guidance on submitting FY 2026 tax proofs.',
                'category': 'Payroll & Benefits',
                'priority': 'Medium',
            }
        ),
    )
    assert (
        len(
            db_session.scalars(
                select(HRTicket).where(HRTicket.employee_id == arun.id)
            ).all()
        )
        == initial_tickets
    )
    tkt_exec = confirm_pending_action(db_session, arun, tkt_draft.action.id, True)
    assert tkt_exec.action_status == 'Executed'
    assert tkt_exec.created_record_id is not None
    assert (
        len(
            db_session.scalars(
                select(HRTicket).where(HRTicket.employee_id == arun.id)
            ).all()
        )
        == initial_tickets + 1
    )


def test_confirmation_security_expiry_tamper_ownership_and_cancel(
    db_session: Session,
) -> None:
    arun = _get_emp(db_session, 'arun.kumar@acme-enterprise.demo')
    meera = _get_emp(db_session, 'meera.nair@acme-enterprise.demo')

    # Unknown action ID -> 404
    with pytest.raises(ResourceNotFoundError):
        confirm_pending_action(db_session, arun, 'ACT-DOESNOTEXIST', True)

    # Cross-employee confirm & cancel rejected with 403
    arun_draft = prepare_write_action_draft(
        db_session,
        arun,
        None,
        'create_hr_support_ticket',
        json.dumps(
            {
                'subject': 'Salary slip period missing',
                'description': 'November salary slip is not visible in portal.',
                'category': 'Payroll & Benefits',
                'priority': 'High',
            }
        ),
    )
    with pytest.raises(AuthorizationError):
        confirm_pending_action(db_session, meera, arun_draft.action.id, True)
    with pytest.raises(AuthorizationError):
        cancel_pending_action(db_session, meera, arun_draft.action.id)

    # Cancellation prevents subsequent confirmation
    cancelled = cancel_pending_action(db_session, arun, arun_draft.action.id)
    assert cancelled.action_status == 'Cancelled'
    with pytest.raises(BusinessRuleError):
        confirm_pending_action(db_session, arun, arun_draft.action.id, True)

    # Expired action rejected & transitioned to Expired
    exp_draft = prepare_write_action_draft(
        db_session,
        arun,
        None,
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-02-01',
                'end_date': '2027-02-01',
                'reason': 'Expired test check',
            }
        ),
    )
    exp_draft.action.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    db_session.commit()
    with pytest.raises(BusinessRuleError, match='expired'):
        confirm_pending_action(db_session, arun, exp_draft.action.id, True)
    db_session.refresh(exp_draft.action)
    assert exp_draft.action.status == PendingActionStatus.EXPIRED

    # HMAC payload tampering detected & blocked before execution
    tamper_draft = prepare_write_action_draft(
        db_session,
        arun,
        None,
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-02-03',
                'end_date': '2027-02-03',
                'reason': 'Legitimate single day request',
            }
        ),
    )
    # Tamper stored payload without recomputing HMAC
    tampered_payload = json.loads(tamper_draft.action.payload_json)
    tampered_payload['endDate'] = '2027-02-05'
    tamper_draft.action.payload_json = json.dumps(
        tampered_payload, sort_keys=True, separators=(',', ':')
    )
    db_session.commit()

    with pytest.raises(BusinessRuleError, match='integrity verification failed'):
        confirm_pending_action(db_session, arun, tamper_draft.action.id, True)
    db_session.refresh(tamper_draft.action)
    assert tamper_draft.action.status == PendingActionStatus.FAILED

    # Executed action cannot be cancelled afterwards
    exec_draft = prepare_write_action_draft(
        db_session,
        arun,
        None,
        'create_hr_support_ticket',
        json.dumps(
            {
                'subject': 'Address change update',
                'description': 'Please update residential address in HR records.',
                'category': 'Workplace & HR Operations',
                'priority': 'Low',
            }
        ),
    )
    exec_res = confirm_pending_action(db_session, arun, exec_draft.action.id, True)
    assert exec_res.action_status == 'Executed'
    with pytest.raises(BusinessRuleError):
        cancel_pending_action(db_session, arun, exec_draft.action.id)


def test_concurrent_confirmation_cannot_create_duplicate_records(tmp_path) -> None:
    """Two simultaneous confirmation attempts execute exactly once via atomic claim."""
    db_file = tmp_path / 'concurrent_confirm.db'
    engine = create_engine(
        f'sqlite:///{db_file}',
        connect_args={'check_same_thread': False},
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    seed_db = SessionLocal()
    seed_initial_data(seed_db)
    arun = _get_emp(seed_db, 'arun.kumar@acme-enterprise.demo')
    initial_count = len(
        seed_db.scalars(
            select(LeaveRequest).where(LeaveRequest.employee_id == arun.id)
        ).all()
    )
    draft = prepare_write_action_draft(
        seed_db,
        arun,
        'conv-race',
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-03-10',
                'end_date': '2027-03-10',
                'reason': 'Concurrency duplicate protection test',
            }
        ),
    )
    action_id = draft.action.id
    arun_id = arun.id
    seed_db.close()

    def try_confirm() -> str:
        local_db = SessionLocal()
        try:
            emp = local_db.scalar(select(Employee).where(Employee.id == arun_id))
            assert emp is not None
            res = confirm_pending_action(local_db, emp, action_id, True)
            return f'OK:{res.created_record_id}'
        except BusinessRuleError as exc:
            return f'REJECTED:{exc.message}'
        finally:
            local_db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(try_confirm), pool.submit(try_confirm)]
        outcomes = [f.result() for f in futures]

    ok_outcomes = [o for o in outcomes if o.startswith('OK:')]
    rej_outcomes = [o for o in outcomes if o.startswith('REJECTED:')]
    assert len(ok_outcomes) == 1
    assert len(rej_outcomes) == 1

    verify_db = SessionLocal()
    final_count = len(
        verify_db.scalars(
            select(LeaveRequest).where(LeaveRequest.employee_id == arun_id)
        ).all()
    )
    verify_db.close()
    assert final_count == initial_count + 1

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_pending_draft_expiry_serializes_with_explicit_utc_timezone_and_15_min_instant(
    db_session: Session,
) -> None:
    """DEF-UI-002: Pending confirmation expiry must serialize with explicit UTC designator."""
    from schemas.assistant import AssistantChatResponse

    arun = _get_emp(db_session, 'arun.kumar@acme-enterprise.demo')
    settings = get_settings()

    before_utc = datetime.now(timezone.utc)
    prepared = prepare_write_action_draft(
        db_session,
        arun,
        'conv-utc-expiry-regression',
        'submit_leave_request',
        json.dumps(
            {
                'leave_type': 'Casual Leave',
                'start_date': '2027-08-20',
                'end_date': '2027-08-20',
                'reason': 'UTC serialization regression test',
            }
        ),
    )
    after_utc = datetime.now(timezone.utc)

    assert prepared.draft.expires_at is not None
    assert prepared.draft.expires_at.tzinfo == timezone.utc

    serialized_draft = json.loads(prepared.draft.model_dump_json(by_alias=True))
    expires_str = serialized_draft['expiresAt']
    assert expires_str.endswith('Z') or expires_str.endswith('+00:00')

    parsed_instant = datetime.fromisoformat(expires_str.replace('Z', '+00:00'))
    expected_ttl = timedelta(minutes=settings.agent_confirmation_ttl_minutes)
    assert before_utc + expected_ttl - timedelta(seconds=5) <= parsed_instant
    assert parsed_instant <= after_utc + expected_ttl + timedelta(seconds=5)

    # Even if a naive DB timestamp is passed to AssistantChatResponse, it serializes as UTC
    naive_utc = prepared.action.expires_at.replace(tzinfo=None)
    chat_res = AssistantChatResponse(
        id='msg-utc-check',
        answer='Draft prepared.',
        content='Draft prepared.',
        timestamp=datetime.now(timezone.utc).replace(tzinfo=None),
        response_type='pending_confirmation',
        confirmation_draft=prepared.draft,
        pending_action_id=prepared.action.id,
        action_type='leave_request',
        expires_at=naive_utc,
    )
    chat_json = json.loads(chat_res.model_dump_json(by_alias=True))
    assert chat_json['expiresAt'].endswith('Z') or chat_json['expiresAt'].endswith('+00:00')
    assert chat_json['timestamp'].endswith('Z') or chat_json['timestamp'].endswith('+00:00')
