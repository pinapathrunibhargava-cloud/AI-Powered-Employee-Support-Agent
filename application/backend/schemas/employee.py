from datetime import date

from schemas.auth import AuthUserResponse
from schemas.common import CamelModel


class LeaveBalanceResponse(CamelModel):
    annual_total: int
    annual_used: int
    annual_remaining: int
    sick_total: int
    sick_used: int
    sick_remaining: int
    casual_total: int
    casual_used: int
    casual_remaining: int
    total_entitlement: int


class EmployeeRecordResponse(CamelModel):
    id: str
    employee_code: str
    name: str
    email: str
    department: str
    title: str
    location: str
    joined_date: date
    leave_balance: LeaveBalanceResponse
    active_requests_count: int


class EmployeeProfileResponse(CamelModel):
    user: AuthUserResponse
    location: str
    joined_date: date
    leave_balance: LeaveBalanceResponse
