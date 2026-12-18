from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.deps import require_employee, require_hr
from db.session import get_db
from models.employee import Employee
from schemas.employee import (
    EmployeeProfileResponse,
    EmployeeRecordResponse,
    LeaveBalanceResponse,
)
from services import employee_service

employee_router = APIRouter(prefix='/employee', tags=['Employee Self-Service'])
hr_employee_router = APIRouter(prefix='/hr/employees', tags=['HR Employee Directory'])


@employee_router.get('/profile', response_model=EmployeeProfileResponse)
def get_my_profile(
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> EmployeeProfileResponse:
    """Retrieve the authenticated employee's own profile and leave balance."""
    return employee_service.get_employee_profile(db, current_user)


@employee_router.get('/leave-balance', response_model=LeaveBalanceResponse)
def get_my_leave_balance(
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> LeaveBalanceResponse:
    """Retrieve the authenticated employee's leave balance."""
    return employee_service.get_employee_balance(db, current_user.id)


@hr_employee_router.get('', response_model=list[EmployeeRecordResponse])
def list_employees(
    _: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> list[EmployeeRecordResponse]:
    """List all employees and their leave balances (HR-only)."""
    return employee_service.list_all_employees(db)
