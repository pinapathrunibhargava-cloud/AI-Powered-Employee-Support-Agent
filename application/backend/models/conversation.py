from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AssistantConversation(Base):
    """Server-persisted AI Assistant conversation thread owned by one employee."""

    __tablename__ = 'assistant_conversations'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey('employees.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(
        String(120), nullable=False, default='New Support Conversation'
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        index=True,
    )

    employee: Mapped['Employee'] = relationship(
        'Employee',
        foreign_keys=[employee_id],
        back_populates='assistant_conversations',
    )
    messages: Mapped[list['AssistantMessage']] = relationship(
        'AssistantMessage',
        back_populates='conversation',
        cascade='all, delete-orphan',
        order_by='AssistantMessage.created_at.asc()',
    )


class AssistantMessage(Base):
    """Persisted user or assistant turn belonging to an AssistantConversation."""

    __tablename__ = 'assistant_messages'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    conversation_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey('assistant_conversations.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    response_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    retrieval_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_fallback_notice: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    used_knowledge_base: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, index=True
    )

    conversation: Mapped['AssistantConversation'] = relationship(
        'AssistantConversation',
        back_populates='messages',
    )
