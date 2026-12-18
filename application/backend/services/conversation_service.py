from datetime import datetime, timedelta, timezone
from typing import Any
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from core.exceptions import AuthorizationError, ResourceNotFoundError
from models.agent import PendingActionStatus, PendingAgentAction
from models.conversation import AssistantConversation, AssistantMessage
from models.employee import Employee
from schemas.assistant import (
    AgentToolExecutionResponse,
    AssistantChatResponse,
    AssistantConfirmResponse,
    AssistantHistoryTurn,
    ConfirmationDraftResponse,
    ConversationDeleteResponse,
    ConversationDetailResponse,
    ConversationMessageResponse,
    ConversationSummaryResponse,
    SourceCitationResponse,
)

DEFAULT_CONVERSATION_TITLE = 'New Support Conversation'
MAX_SERVER_HISTORY_TURNS = 8


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def derive_conversation_title(prompt: str) -> str:
    """Derive a concise thread title from the first employee prompt."""
    cleaned = ' '.join(prompt.strip().split())
    if not cleaned:
        return DEFAULT_CONVERSATION_TITLE
    if len(cleaned) <= 42:
        return cleaned
    return f'{cleaned[:42]}…'


def _normalize_optional_title(title: str | None) -> str:
    if not title:
        return DEFAULT_CONVERSATION_TITLE
    cleaned = ' '.join(title.strip().split())
    if not cleaned:
        return DEFAULT_CONVERSATION_TITLE
    return cleaned[:120]


def _map_action_to_draft_status(action: PendingAgentAction, now: datetime) -> str:
    if action.status == PendingActionStatus.PENDING:
        if _ensure_utc(action.expires_at) <= now:
            return 'expired'
        return 'pending'
    if action.status in (PendingActionStatus.CONFIRMED, PendingActionStatus.EXECUTED):
        return 'confirmed'
    if action.status == PendingActionStatus.CANCELLED:
        return 'cancelled'
    if action.status == PendingActionStatus.EXPIRED:
        return 'expired'
    return 'failed'


def _serialize_chat_metadata(response: AssistantChatResponse) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if response.citations:
        data['citations'] = [
            c.model_dump(mode='json', by_alias=True) for c in response.citations
        ]
    if response.tool_execution is not None:
        data['toolExecution'] = response.tool_execution.model_dump(
            mode='json', by_alias=True
        )
    if response.confirmation_draft is not None:
        data['confirmationDraft'] = response.confirmation_draft.model_dump(
            mode='json', by_alias=True
        )
    if response.pending_action_id is not None:
        data['pendingActionId'] = response.pending_action_id
    if response.action_type is not None:
        data['actionType'] = response.action_type
    if response.expires_at is not None:
        data['expiresAt'] = _ensure_utc(response.expires_at).isoformat()
    if response.structured_result is not None:
        data['structuredResult'] = response.structured_result
    return data


def _serialize_confirm_metadata(response: AssistantConfirmResponse) -> dict[str, Any]:
    data: dict[str, Any] = {
        'toolExecution': response.tool_execution.model_dump(
            mode='json', by_alias=True
        ),
        'actionType': response.action_type,
        'draftId': response.draft_id,
    }
    if response.created_record_id is not None:
        data['createdRecordId'] = response.created_record_id
    if response.structured_result is not None:
        data['structuredResult'] = response.structured_result
    return data


def _build_message_response(
    msg: AssistantMessage,
    actions_by_id: dict[str, PendingAgentAction],
    now: datetime,
) -> ConversationMessageResponse:
    meta = msg.metadata_json if isinstance(msg.metadata_json, dict) else {}

    raw_citations = meta.get('citations') or []
    citations = [
        SourceCitationResponse.model_validate(item) for item in raw_citations
    ]

    raw_tool = meta.get('toolExecution')
    tool_execution = (
        AgentToolExecutionResponse.model_validate(raw_tool)
        if isinstance(raw_tool, dict)
        else None
    )

    raw_draft = meta.get('confirmationDraft')
    confirmation_draft = (
        ConfirmationDraftResponse.model_validate(raw_draft)
        if isinstance(raw_draft, dict)
        else None
    )

    pending_action_id = meta.get('pendingActionId')
    if (
        isinstance(pending_action_id, str)
        and pending_action_id in actions_by_id
        and confirmation_draft is not None
    ):
        action = actions_by_id[pending_action_id]
        confirmation_draft = confirmation_draft.model_copy(
            update={
                'status': _map_action_to_draft_status(action, now),
                'created_record_id': action.execution_result_ref
                or confirmation_draft.created_record_id,
                'expires_at': _ensure_utc(action.expires_at),
            }
        )

    return ConversationMessageResponse(
        id=msg.id,
        role=msg.role,  # type: ignore[arg-type]
        content=msg.content,
        timestamp=_ensure_utc(msg.created_at),
        response_type=msg.response_type,  # type: ignore[arg-type]
        citations=citations,
        used_knowledge_base=msg.used_knowledge_base,
        retrieval_status=msg.retrieval_status,  # type: ignore[arg-type]
        is_fallback_notice=msg.is_fallback_notice,
        tool_execution=tool_execution,
        confirmation_draft=confirmation_draft,
        pending_action_id=pending_action_id
        if isinstance(pending_action_id, str)
        else None,
        action_type=meta.get('actionType'),
        expires_at=meta.get('expiresAt'),
        structured_result=meta.get('structuredResult'),
        created_record_id=meta.get('createdRecordId'),
    )


def get_owned_conversation(
    db: Session,
    employee_id: str,
    conversation_id: str,
) -> AssistantConversation:
    """Return an owned AssistantConversation or raise 404/403 on missing or foreign ownership."""
    conversation = db.get(AssistantConversation, conversation_id)
    if conversation is None:
        raise ResourceNotFoundError('Conversation not found.')
    if conversation.employee_id != employee_id:
        raise AuthorizationError(
            'You do not have permission to access this conversation.'
        )
    return conversation


def create_conversation(
    db: Session,
    employee: Employee,
    title: str | None = None,
) -> ConversationDetailResponse:
    """Create and persist a new empty conversation owned by the authenticated employee."""
    now = datetime.now(timezone.utc)
    conv = AssistantConversation(
        id=f'conv-{uuid.uuid4().hex[:12]}',
        employee_id=employee.id,
        title=_normalize_optional_title(title),
        created_at=now,
        updated_at=now,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        created_at=_ensure_utc(conv.created_at),
        updated_at=_ensure_utc(conv.updated_at),
        messages=[],
    )


def list_employee_conversations(
    db: Session,
    employee_id: str,
) -> list[ConversationSummaryResponse]:
    """List conversations belonging strictly to employee_id, newest activity first."""
    stmt = (
        select(
            AssistantConversation,
            func.count(AssistantMessage.id).label('msg_count'),
        )
        .outerjoin(
            AssistantMessage,
            AssistantMessage.conversation_id == AssistantConversation.id,
        )
        .where(AssistantConversation.employee_id == employee_id)
        .group_by(AssistantConversation.id)
        .order_by(
            AssistantConversation.updated_at.desc(),
            AssistantConversation.created_at.desc(),
        )
    )
    rows = db.execute(stmt).all()
    return [
        ConversationSummaryResponse(
            id=conv.id,
            title=conv.title,
            created_at=_ensure_utc(conv.created_at),
            updated_at=_ensure_utc(conv.updated_at),
            message_count=int(msg_count or 0),
        )
        for conv, msg_count in rows
    ]


def get_conversation_detail(
    db: Session,
    employee_id: str,
    conversation_id: str,
) -> ConversationDetailResponse:
    """Retrieve an employee-owned conversation with chronological messages and live action states."""
    conv = get_owned_conversation(db, employee_id, conversation_id)
    messages = list(
        db.scalars(
            select(AssistantMessage)
            .where(AssistantMessage.conversation_id == conv.id)
            .order_by(AssistantMessage.created_at.asc(), AssistantMessage.id.asc())
        ).all()
    )

    action_ids = [
        meta['pendingActionId']
        for msg in messages
        if isinstance(msg.metadata_json, dict)
        and isinstance((meta := msg.metadata_json).get('pendingActionId'), str)
    ]
    actions_by_id: dict[str, PendingAgentAction] = {}
    if action_ids:
        action_rows = db.scalars(
            select(PendingAgentAction).where(
                PendingAgentAction.id.in_(action_ids),
                PendingAgentAction.employee_id == employee_id,
            )
        ).all()
        actions_by_id = {row.id: row for row in action_rows}

    now = datetime.now(timezone.utc)
    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        created_at=_ensure_utc(conv.created_at),
        updated_at=_ensure_utc(conv.updated_at),
        messages=[
            _build_message_response(msg, actions_by_id, now) for msg in messages
        ],
    )


def get_server_history_turns(
    db: Session,
    employee_id: str,
    conversation_id: str,
    limit: int = MAX_SERVER_HISTORY_TURNS,
) -> list[AssistantHistoryTurn]:
    """Load up to the latest N non-fallback turns from MySQL for an owned conversation."""
    get_owned_conversation(db, employee_id, conversation_id)
    rows = list(
        db.scalars(
            select(AssistantMessage)
            .where(
                AssistantMessage.conversation_id == conversation_id,
                AssistantMessage.is_fallback_notice.is_(False),
                AssistantMessage.role.in_(('user', 'assistant')),
            )
            .order_by(AssistantMessage.created_at.desc(), AssistantMessage.id.desc())
            .limit(limit)
        ).all()
    )
    rows.reverse()

    turns: list[AssistantHistoryTurn] = []
    for row in rows:
        cleaned = row.content.strip()
        if cleaned:
            turns.append(
                AssistantHistoryTurn(
                    role=row.role,  # type: ignore[arg-type]
                    content=cleaned[:2000],
                )
            )
    return turns


def persist_chat_exchange(
    db: Session,
    conversation: AssistantConversation,
    user_content: str,
    assistant_response: AssistantChatResponse,
    user_timestamp: datetime | None = None,
) -> AssistantConversation:
    """Atomically store user + assistant turns and update conversation title and updated_at."""
    # Guard against duplicate persistence for the same response ID
    existing_assistant = db.get(AssistantMessage, assistant_response.id)
    if existing_assistant is not None:
        return conversation

    msg_count = (
        db.scalar(
            select(func.count(AssistantMessage.id)).where(
                AssistantMessage.conversation_id == conversation.id
            )
        )
        or 0
    )

    user_ts = _ensure_utc(user_timestamp or assistant_response.timestamp)
    assistant_ts = _ensure_utc(assistant_response.timestamp)
    if assistant_ts <= user_ts:
        assistant_ts = user_ts + timedelta(milliseconds=1)

    user_msg = AssistantMessage(
        id=f'msg-user-{uuid.uuid4().hex[:10]}',
        conversation_id=conversation.id,
        role='user',
        content=user_content,
        response_type=None,
        retrieval_status=None,
        is_fallback_notice=False,
        used_knowledge_base=False,
        metadata_json=None,
        created_at=user_ts,
    )
    assistant_msg = AssistantMessage(
        id=assistant_response.id,
        conversation_id=conversation.id,
        role='assistant',
        content=assistant_response.content,
        response_type=assistant_response.response_type,
        retrieval_status=assistant_response.retrieval_status,
        is_fallback_notice=assistant_response.is_fallback_notice,
        used_knowledge_base=assistant_response.used_knowledge_base,
        metadata_json=_serialize_chat_metadata(assistant_response),
        created_at=assistant_ts,
    )

    if msg_count == 0 and conversation.title == DEFAULT_CONVERSATION_TITLE:
        conversation.title = derive_conversation_title(user_content)
    conversation.updated_at = assistant_ts

    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()
    db.refresh(conversation)
    return conversation


def persist_action_receipt_if_conversation_exists(
    db: Session,
    employee_id: str,
    conversation_id: str | None,
    confirm_response: AssistantConfirmResponse,
) -> AssistantMessage | None:
    """Persist confirmation/cancellation receipt only if the parent conversation still exists."""
    if not conversation_id:
        return None

    conversation = db.scalar(
        select(AssistantConversation).where(
            AssistantConversation.id == conversation_id,
            AssistantConversation.employee_id == employee_id,
        )
    )
    if conversation is None:
        return None

    if db.get(AssistantMessage, confirm_response.id) is not None:
        return None

    ts = _ensure_utc(confirm_response.timestamp)
    latest_existing = db.scalar(
        select(func.max(AssistantMessage.created_at)).where(
            AssistantMessage.conversation_id == conversation.id
        )
    )
    if latest_existing is not None:
        latest_utc = _ensure_utc(latest_existing)
        if ts <= latest_utc:
            ts = latest_utc + timedelta(milliseconds=1)

    receipt_msg = AssistantMessage(
        id=confirm_response.id,
        conversation_id=conversation.id,
        role='assistant',
        content=confirm_response.content,
        response_type=confirm_response.response_type,
        retrieval_status=None,
        is_fallback_notice=False,
        used_knowledge_base=False,
        metadata_json=_serialize_confirm_metadata(confirm_response),
        created_at=ts,
    )
    conversation.updated_at = ts
    db.add(receipt_msg)
    db.commit()
    db.refresh(receipt_msg)
    return receipt_msg


def delete_conversation(
    db: Session,
    employee_id: str,
    conversation_id: str,
) -> ConversationDeleteResponse:
    """Cancel only Pending actions for an owned conversation, then cascade-delete it."""
    conversation = get_owned_conversation(db, employee_id, conversation_id)
    now = datetime.now(timezone.utc)

    cancel_res = db.execute(
        update(PendingAgentAction)
        .where(
            PendingAgentAction.employee_id == employee_id,
            PendingAgentAction.conversation_id == conversation.id,
            PendingAgentAction.status == PendingActionStatus.PENDING,
        )
        .values(status=PendingActionStatus.CANCELLED, updated_at=now)
    )
    cancelled_count = int(cancel_res.rowcount or 0)

    db.delete(conversation)
    db.commit()

    return ConversationDeleteResponse(
        deleted_id=conversation_id,
        cancelled_pending_actions=cancelled_count,
        message='Conversation and its messages have been deleted.',
    )
