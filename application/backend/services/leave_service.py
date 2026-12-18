from datetime import datetime, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    ResourceNotFoundError,
)
from models.employee import Employee
from models.leave import LeaveBalance, LeaveRequest, LeaveStatus, LeaveType
from schemas.leave import (
    LeaveDecisionRequest,
    LeaveRequestCreate,
    LeaveRequestResponse,
)


def _to_leave_response(req: LeaveRequest) -> LeaveRequestResponse:
    return LeaveRequestResponse(
        id=req.id,
        employee_id=req.employee_id,
        employee_code=req.employee.employee_code if req.employee else '',
        employee_name=req.employee.full_name if req.employee else '',
        department=req.employee.department if req.employee else '',
        leave_type=req.leave_type,
        start_date=req.start_date,
        end_date=req.end_date,
        days=req.days,
        reason=req.reason,
        status=req.status,
        submitted_at=req.submitted_at,
        reviewed_by=req.approving_hr.full_name if req.approving_hr else None,
        decision_note=req.hr_decision_notes,
        reviewed_at=req.reviewed_at,
    )


def _remaining_for_type(balance: LeaveBalance, leave_type: LeaveType) -> int:
    if leave_type == LeaveType.ANNUAL:
        return balance.annual_remaining
    if leave_type == LeaveType.SICK:
        return balance.sick_remaining
    return balance.casual_remaining


def _consume_balance(balance: LeaveBalance, leave_type: LeaveType, days: int) -> None:
    remaining = _remaining_for_type(balance, leave_type)
    if days > remaining:
        raise BusinessRuleError(
            f'Insufficient {leave_type.value} balance ({remaining} days remaining, {days} requested).'
        )
    if leave_type == LeaveType.ANNUAL:
        balance.annual_used += days
    elif leave_type == LeaveType.SICK:
        balance.sick_used += days
    else:
        balance.casual_used += days


def list_employee_leave_requests(
    db: Session, employee_id: str
) -> list[LeaveRequestResponse]:
    rows = db.scalars(
        select(LeaveRequest)
        .options(
            joinedload(LeaveRequest.employee),
            joinedload(LeaveRequest.approving_hr),
        )
        .where(LeaveRequest.employee_id == employee_id)
        .order_by(LeaveRequest.submitted_at.desc())
    ).all()
    return [_to_leave_response(row) for row in rows]


def get_employee_leave_request(
    db: Session, employee_id: str, request_id: str
) -> LeaveRequestResponse:
    row = db.scalar(
        select(LeaveRequest)
        .options(
            joinedload(LeaveRequest.employee),
            joinedload(LeaveRequest.approving_hr),
        )
        .where(LeaveRequest.id == request_id)
    )
    if row is None:
        raise ResourceNotFoundError('Leave request not found.')
    if row.employee_id != employee_id:
        raise AuthorizationError('You can only view your own leave requests.')
    return _to_leave_response(row)


def validate_leave_submission(
    db: Session, employee_id: str, payload: LeaveRequestCreate
) -> int:
    """Validate leave dates and remaining balance without mutating database state."""
    days = (payload.end_date - payload.start_date).days + 1
    if days < 1:
        raise BusinessRuleError('Leave duration must be at least 1 day.')

    balance = db.scalar(
        select(LeaveBalance).where(LeaveBalance.employee_id == employee_id)
    )
    if balance is None:
        raise ResourceNotFoundError('Leave balance record not found.')

    remaining = _remaining_for_type(balance, payload.leave_type)
    if days > remaining:
        raise BusinessRuleError(
            f'Requested {days} day(s) exceeds available {payload.leave_type.value} balance ({remaining} remaining).'
        )
    return days


def create_leave_request(
    db: Session,
    employee: Employee,
    payload: LeaveRequestCreate,
    commit: bool = True,
) -> LeaveRequestResponse:
    days = validate_leave_submission(db, employee.id, payload)

    request_id = f'LR-{datetime.now(timezone.utc).year}-{uuid.uuid4().hex[:6].upper()}'
    leave_req = LeaveRequest(
        id=request_id,
        employee_id=employee.id,
        leave_type=payload.leave_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        days=days,
        reason=payload.reason.strip(),
        status=LeaveStatus.PENDING,
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(leave_req)
    if not commit:
        db.flush()
        leave_req.employee = employee
        return _to_leave_response(leave_req)

    db.commit()
    db.refresh(leave_req)

    loaded = db.scalar(
        select(LeaveRequest)
        .options(
            joinedload(LeaveRequest.employee),
            joinedload(LeaveRequest.approving_hr),
        )
        .where(LeaveRequest.id == leave_req.id)
    )
    assert loaded is not None
    return _to_leave_response(loaded)


def list_all_leave_requests(
    db: Session, status_filter: LeaveStatus | None = None
) -> list[LeaveRequestResponse]:
    stmt = (
        select(LeaveRequest)
        .options(
            joinedload(LeaveRequest.employee),
            joinedload(LeaveRequest.approving_hr),
        )
        .order_by(LeaveRequest.submitted_at.desc())
    )
    if status_filter is not None:
        stmt = stmt.where(LeaveRequest.status == status_filter)
    rows = db.scalars(stmt).all()
    return [_to_leave_response(row) for row in rows]


def decide_leave_request(
    db: Session,
    hr_user: Employee,
    request_id: str,
    payload: LeaveDecisionRequest,
) -> LeaveRequestResponse:
    row = db.scalar(
        select(LeaveRequest)
        .options(
            joinedload(LeaveRequest.employee),
            joinedload(LeaveRequest.approving_hr),
        )
        .where(LeaveRequest.id == request_id)
    )
    if row is None:
        raise ResourceNotFoundError('Leave request not found.')

    if row.status != LeaveStatus.PENDING:
        raise BusinessRuleError(
            f'Leave request {row.id} has already been {row.status.value}.'
        )

    new_status = (
        LeaveStatus.APPROVED if payload.status == 'Approved' else LeaveStatus.REJECTED
    )

    if new_status == LeaveStatus.APPROVED:
        balance = db.scalar(
            select(LeaveBalance).where(LeaveBalance.employee_id == row.employee_id)
        )
        if balance is None:
            raise ResourceNotFoundError('Employee leave balance record not found.')
        _consume_balance(balance, row.leave_type, row.days)

    row.status = new_status
    row.approving_hr_id = hr_user.id
    row.hr_decision_notes = (
        payload.decision_note.strip() if payload.decision_note else None
    )
    row.reviewed_at = datetime.now(timezone.utc)

    db.commit()

    updated = db.scalar(
        select(LeaveRequest)
        .options(
            joinedload(LeaveRequest.employee),
            joinedload(LeaveRequest.approving_hr),
        )
        .where(LeaveRequest.id == row.id)
    )
    assert updated is not None
    return _to_leave_response(updated)
