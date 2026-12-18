from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from core.exceptions import ResourceNotFoundError
from models.employee import Employee
from models.leave import LeaveBalance, LeaveRequest, LeaveStatus
from models.ticket import HRTicket, TicketStatus
from schemas.employee import (
    EmployeeProfileResponse,
    EmployeeRecordResponse,
    LeaveBalanceResponse,
)
from services.auth_service import to_auth_user_response


def to_leave_balance_response(balance: LeaveBalance) -> LeaveBalanceResponse:
    return LeaveBalanceResponse(
        annual_total=balance.annual_total,
        annual_used=balance.annual_used,
        annual_remaining=balance.annual_remaining,
        sick_total=balance.sick_total,
        sick_used=balance.sick_used,
        sick_remaining=balance.sick_remaining,
        casual_total=balance.casual_total,
        casual_used=balance.casual_used,
        casual_remaining=balance.casual_remaining,
        total_entitlement=balance.total_entitlement,
    )


def get_employee_balance(db: Session, employee_id: str) -> LeaveBalanceResponse:
    balance = db.scalar(
        select(LeaveBalance).where(LeaveBalance.employee_id == employee_id)
    )
    if balance is None:
        raise ResourceNotFoundError('Leave balance record not found for employee.')
    return to_leave_balance_response(balance)


def get_employee_profile(db: Session, employee: Employee) -> EmployeeProfileResponse:
    balance = get_employee_balance(db, employee.id)
    return EmployeeProfileResponse(
        user=to_auth_user_response(employee),
        location=employee.location,
        joined_date=employee.joined_date,
        leave_balance=balance,
    )


def list_all_employees(db: Session) -> list[EmployeeRecordResponse]:
    employees = db.scalars(
        select(Employee)
        .options(joinedload(Employee.leave_balance))
        .order_by(Employee.employee_code.asc())
    ).all()

    pending_leave_counts = dict(
        db.execute(
            select(LeaveRequest.employee_id, func.count(LeaveRequest.id))
            .where(LeaveRequest.status == LeaveStatus.PENDING)
            .group_by(LeaveRequest.employee_id)
        ).all()
    )
    open_ticket_counts = dict(
        db.execute(
            select(HRTicket.employee_id, func.count(HRTicket.id))
            .where(HRTicket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS]))
            .group_by(HRTicket.employee_id)
        ).all()
    )

    records: list[EmployeeRecordResponse] = []
    for emp in employees:
        if emp.leave_balance is None:
            continue
        active_count = (
            int(pending_leave_counts.get(emp.id, 0))
            + int(open_ticket_counts.get(emp.id, 0))
        )
        records.append(
            EmployeeRecordResponse(
                id=emp.id,
                employee_code=emp.employee_code,
                name=emp.full_name,
                email=emp.email,
                department=emp.department,
                title=emp.title,
                location=emp.location,
                joined_date=emp.joined_date,
                leave_balance=to_leave_balance_response(emp.leave_balance),
                active_requests_count=active_count,
            )
        )
    return records
