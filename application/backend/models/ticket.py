import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class TicketCategory(str, enum.Enum):
    PAYROLL_BENEFITS = 'Payroll & Benefits'
    LEAVE_ATTENDANCE = 'Leave & Attendance'
    POLICY_CLARIFICATION = 'Policy Clarification'
    ONBOARDING_ACCESS = 'Onboarding & Access'
    WORKPLACE_OPERATIONS = 'Workplace & HR Operations'


class TicketPriority(str, enum.Enum):
    LOW = 'Low'
    MEDIUM = 'Medium'
    HIGH = 'High'


class TicketStatus(str, enum.Enum):
    OPEN = 'Open'
    IN_PROGRESS = 'In Progress'
    RESOLVED = 'Resolved'
    CLOSED = 'Closed'


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class HRTicket(Base):
    """Employee-raised HR support ticket managed by HR personnel."""

    __tablename__ = 'hr_tickets'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[TicketCategory] = mapped_column(
        SAEnum(
            TicketCategory,
            name='ticket_category_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        SAEnum(
            TicketPriority,
            name='ticket_priority_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=TicketPriority.MEDIUM,
    )
    status: Mapped[TicketStatus] = mapped_column(
        SAEnum(
            TicketStatus,
            name='ticket_status_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=TicketStatus.OPEN,
        index=True,
    )
    resolution_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_hr_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    employee: Mapped['Employee'] = relationship(
        'Employee',
        foreign_keys=[employee_id],
        back_populates='tickets',
    )
    assigned_hr: Mapped['Employee | None'] = relationship(
        'Employee',
        foreign_keys=[assigned_hr_id],
        back_populates='assigned_tickets',
    )
    comments: Mapped[list['TicketComment']] = relationship(
        'TicketComment',
        back_populates='ticket',
        cascade='all, delete-orphan',
        order_by='TicketComment.created_at',
    )


class TicketComment(Base):
    """Audit trail of comments and resolution updates on an HR support ticket."""

    __tablename__ = 'ticket_comments'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    ticket_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('hr_tickets.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    author_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    is_resolution: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    ticket: Mapped['HRTicket'] = relationship('HRTicket', back_populates='comments')
    author: Mapped['Employee'] = relationship(
        'Employee', back_populates='ticket_comments'
    )
