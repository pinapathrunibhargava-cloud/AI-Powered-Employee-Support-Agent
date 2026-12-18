import enum
from datetime import date, datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class LeaveType(str, enum.Enum):
    ANNUAL = 'Annual Leave'
    SICK = 'Sick Leave'
    CASUAL = 'Casual Leave'


class LeaveStatus(str, enum.Enum):
    PENDING = 'Pending'
    APPROVED = 'Approved'
    REJECTED = 'Rejected'


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LeaveBalance(Base):
    """Employee leave balance tracking (default entitlement: 8 Annual + 5 Sick + 3 Casual = 16 days)."""

    __tablename__ = 'leave_balances'
    __table_args__ = (
        CheckConstraint('annual_total >= 0', name='ck_annual_total_non_neg'),
        CheckConstraint('annual_used >= 0', name='ck_annual_used_non_neg'),
        CheckConstraint('annual_used <= annual_total', name='ck_annual_used_lte_total'),
        CheckConstraint('sick_total >= 0', name='ck_sick_total_non_neg'),
        CheckConstraint('sick_used >= 0', name='ck_sick_used_non_neg'),
        CheckConstraint('sick_used <= sick_total', name='ck_sick_used_lte_total'),
        CheckConstraint('casual_total >= 0', name='ck_casual_total_non_neg'),
        CheckConstraint('casual_used >= 0', name='ck_casual_used_non_neg'),
        CheckConstraint('casual_used <= casual_total', name='ck_casual_used_lte_total'),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True,
    )

    annual_total: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    annual_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    sick_total: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    sick_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    casual_total: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    casual_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    employee: Mapped['Employee'] = relationship(
        'Employee', back_populates='leave_balance'
    )

    @property
    def annual_remaining(self) -> int:
        return max(0, self.annual_total - self.annual_used)

    @property
    def sick_remaining(self) -> int:
        return max(0, self.sick_total - self.sick_used)

    @property
    def casual_remaining(self) -> int:
        return max(0, self.casual_total - self.casual_used)

    @property
    def total_entitlement(self) -> int:
        return self.annual_total + self.sick_total + self.casual_total


class LeaveRequest(Base):
    """Submitted employee leave application and HR approval record."""

    __tablename__ = 'leave_requests'
    __table_args__ = (
        CheckConstraint('end_date >= start_date', name='ck_leave_end_gte_start'),
        CheckConstraint('days >= 1', name='ck_leave_days_positive'),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    leave_type: Mapped[LeaveType] = mapped_column(
        SAEnum(
            LeaveType,
            name='leave_type_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    days: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[LeaveStatus] = mapped_column(
        SAEnum(
            LeaveStatus,
            name='leave_status_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=LeaveStatus.PENDING,
        index=True,
    )
    hr_decision_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    approving_hr_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    employee: Mapped['Employee'] = relationship(
        'Employee',
        foreign_keys=[employee_id],
        back_populates='leave_requests',
    )
    approving_hr: Mapped['Employee | None'] = relationship(
        'Employee',
        foreign_keys=[approving_hr_id],
        back_populates='reviewed_leave_requests',
    )
