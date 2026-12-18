import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


class PendingActionType(str, enum.Enum):
    LEAVE_REQUEST = 'leave_request'
    HR_TICKET = 'hr_ticket'


class PendingActionStatus(str, enum.Enum):
    PENDING = 'Pending'
    CONFIRMED = 'Confirmed'
    EXECUTED = 'Executed'
    CANCELLED = 'Cancelled'
    EXPIRED = 'Expired'
    FAILED = 'Failed'


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PendingAgentAction(Base):
    """Employee-bound, expiring, HMAC-protected pending write action awaiting explicit confirmation."""

    __tablename__ = 'pending_agent_actions'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    conversation_id: Mapped[str | None] = mapped_column(
        String(120), nullable=True, index=True
    )
    tool_name: Mapped[str] = mapped_column(String(64), nullable=False)
    action_type: Mapped[PendingActionType] = mapped_column(
        SAEnum(
            PendingActionType,
            name='pending_action_type_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
    )
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    payload_hmac: Mapped[str] = mapped_column(String(64), nullable=False)
    summary_fields_json: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[PendingActionStatus] = mapped_column(
        SAEnum(
            PendingActionStatus,
            name='pending_action_status_enum',
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        nullable=False,
        default=PendingActionStatus.PENDING,
        index=True,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    execution_result_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    employee: Mapped['Employee'] = relationship(
        'Employee',
        foreign_keys=[employee_id],
        back_populates='pending_agent_actions',
    )
