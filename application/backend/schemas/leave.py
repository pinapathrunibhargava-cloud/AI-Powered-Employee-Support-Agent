from datetime import date, datetime
from typing import Literal

from pydantic import Field, model_validator

from models.leave import LeaveStatus, LeaveType
from schemas.common import CamelModel


class LeaveRequestCreate(CamelModel):
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=1000)

    @model_validator(mode='after')
    def validate_date_range(self) -> 'LeaveRequestCreate':
        if self.end_date < self.start_date:
            raise ValueError('End date cannot be earlier than start date.')
        return self


class LeaveDecisionRequest(CamelModel):
    status: Literal['Approved', 'Rejected']
    decision_note: str | None = Field(default=None, max_length=1000)


class LeaveRequestResponse(CamelModel):
    id: str
    employee_id: str
    employee_code: str = ''
    employee_name: str
    department: str
    leave_type: LeaveType
    start_date: date
    end_date: date
    days: int
    reason: str
    status: LeaveStatus
    submitted_at: datetime
    reviewed_by: str | None = None
    decision_note: str | None = None
    reviewed_at: datetime | None = None
