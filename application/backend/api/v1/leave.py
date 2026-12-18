from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from api.deps import require_employee, require_hr
from db.session import get_db
from models.employee import Employee
from models.leave import LeaveStatus
from schemas.leave import (
    LeaveDecisionRequest,
    LeaveRequestCreate,
    LeaveRequestResponse,
)
from services import leave_service

employee_leave_router = APIRouter(
    prefix='/employee/leave-requests', tags=['Employee Leave Requests']
)
hr_leave_router = APIRouter(
    prefix='/hr/leave-requests', tags=['HR Leave Management']
)


@employee_leave_router.get('', response_model=list[LeaveRequestResponse])
def list_my_leave_requests(
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> list[LeaveRequestResponse]:
    """List leave requests belonging strictly to the authenticated employee."""
    return leave_service.list_employee_leave_requests(db, current_user.id)


@employee_leave_router.post(
    '',
    response_model=LeaveRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_my_leave_request(
    payload: LeaveRequestCreate,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> LeaveRequestResponse:
    """Create a Pending leave request for the authenticated employee."""
    return leave_service.create_leave_request(db, current_user, payload)


@employee_leave_router.get('/{request_id}', response_model=LeaveRequestResponse)
def get_my_leave_request(
    request_id: str,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> LeaveRequestResponse:
    """Retrieve a single leave request owned by the authenticated employee."""
    return leave_service.get_employee_leave_request(db, current_user.id, request_id)


@hr_leave_router.get('', response_model=list[LeaveRequestResponse])
def list_all_leave_requests(
    status_filter: LeaveStatus | None = Query(default=None, alias='status'),
    _: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> list[LeaveRequestResponse]:
    """List all employee leave requests for HR review."""
    return leave_service.list_all_leave_requests(db, status_filter)


@hr_leave_router.patch('/{request_id}', response_model=LeaveRequestResponse)
def decide_leave_request(
    request_id: str,
    payload: LeaveDecisionRequest,
    hr_user: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> LeaveRequestResponse:
    """Approve or reject a Pending leave request (HR-only)."""
    return leave_service.decide_leave_request(db, hr_user, request_id, payload)
