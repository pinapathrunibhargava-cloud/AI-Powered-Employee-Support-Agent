import enum
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Enum as SAEnum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class UserRole(str, enum.Enum):
    EMPLOYEE = 'employee'
    HR = 'hr'


class AccountStatus(str, enum.Enum):
    ACTIVE = 'active'
    INACTIVE = 'inactive'


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Employee(Base):
    """Authenticated employee or HR personnel account."""

    __tablename__ = 'employees'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    employee_code: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(100), nullable=False, default='Employee')
    location: Mapped[str] = mapped_column(
        String(100), nullable=False, default='Bengaluru, IN'
    )
    joined_date: Mapped[date] = mapped_column(Date, nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SAEnum(
            UserRole,
            name='user_role_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=UserRole.EMPLOYEE,
    )
    account_status: Mapped[AccountStatus] = mapped_column(
        SAEnum(
            AccountStatus,
            name='account_status_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=AccountStatus.ACTIVE,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    # Relationships
    leave_balance: Mapped['LeaveBalance | None'] = relationship(
        'LeaveBalance',
        back_populates='employee',
        uselist=False,
        cascade='all, delete-orphan',
    )
    leave_requests: Mapped[list['LeaveRequest']] = relationship(
        'LeaveRequest',
        foreign_keys='LeaveRequest.employee_id',
        back_populates='employee',
        cascade='all, delete-orphan',
    )
    reviewed_leave_requests: Mapped[list['LeaveRequest']] = relationship(
        'LeaveRequest',
        foreign_keys='LeaveRequest.approving_hr_id',
        back_populates='approving_hr',
    )
    tickets: Mapped[list['HRTicket']] = relationship(
        'HRTicket',
        foreign_keys='HRTicket.employee_id',
        back_populates='employee',
        cascade='all, delete-orphan',
    )
    assigned_tickets: Mapped[list['HRTicket']] = relationship(
        'HRTicket',
        foreign_keys='HRTicket.assigned_hr_id',
        back_populates='assigned_hr',
    )
    ticket_comments: Mapped[list['TicketComment']] = relationship(
        'TicketComment',
        back_populates='author',
        cascade='all, delete-orphan',
    )
    uploaded_documents: Mapped[list['KnowledgeDocument']] = relationship(
        'KnowledgeDocument',
        foreign_keys='KnowledgeDocument.uploaded_by_id',
        back_populates='uploaded_by',
    )
    pending_agent_actions: Mapped[list['PendingAgentAction']] = relationship(
        'PendingAgentAction',
        foreign_keys='PendingAgentAction.employee_id',
        back_populates='employee',
        cascade='all, delete-orphan',
    )
    assistant_conversations: Mapped[list['AssistantConversation']] = relationship(
        'AssistantConversation',
        foreign_keys='AssistantConversation.employee_id',
        back_populates='employee',
        cascade='all, delete-orphan',
    )
