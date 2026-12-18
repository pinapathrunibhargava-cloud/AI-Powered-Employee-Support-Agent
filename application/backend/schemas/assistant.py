from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

from schemas.common import CamelModel


def _coerce_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


UtcDatetime = Annotated[datetime, AfterValidator(_coerce_utc)]

AuthorizedToolName = Literal[
    'check_leave_balance',
    'submit_leave_request',
    'create_hr_support_ticket',
    'get_leave_request_status',
    'get_hr_ticket_status',
]

AssistantResponseType = Literal[
    'rag_answer',
    'read_only_tool',
    'clarification',
    'pending_confirmation',
    'completed_action',
    'tool_error',
]


class ModuleStatusResponse(CamelModel):
    module: str
    status: str
    detail: str


class AssistantHistoryTurn(CamelModel):
    role: Literal['user', 'assistant']
    content: str = Field(min_length=1, max_length=2000)


class AssistantChatRequest(CamelModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, max_length=100)
    history: list[AssistantHistoryTurn] = Field(default_factory=list, max_length=8)


class SourceCitationResponse(CamelModel):
    id: str
    document_id: str
    document_title: str
    source_filename: str
    filename: str
    category: str
    domain: str
    page_start: int | None = None
    page_end: int | None = None
    chunk_index: int | None = None
    section: str | None = None
    excerpt: str
    relevance_score: float | None = None


class AgentToolExecutionResponse(CamelModel):
    tool_name: AuthorizedToolName
    status: Literal['completed', 'awaiting_confirmation', 'failed']
    summary: str


class ConfirmationDraftFieldResponse(CamelModel):
    label: str
    value: str


class ConfirmationDraftResponse(CamelModel):
    id: str
    action_type: Literal['leave_request', 'hr_ticket']
    status: Literal['pending', 'confirmed', 'cancelled', 'expired', 'failed']
    title: str
    fields: list[ConfirmationDraftFieldResponse]
    expires_at: UtcDatetime | None = None
    created_record_id: str | None = None


class AssistantChatResponse(CamelModel):
    id: str
    conversation_id: str | None = None
    role: Literal['assistant'] = 'assistant'
    answer: str
    content: str
    timestamp: UtcDatetime
    response_type: AssistantResponseType = 'rag_answer'
    citations: list[SourceCitationResponse] = []
    used_knowledge_base: bool = False
    retrieval_status: Literal[
        'success', 'no_relevant_information', 'empty_knowledge_base'
    ] = 'no_relevant_information'
    is_fallback_notice: bool = False
    tool_execution: AgentToolExecutionResponse | None = None
    confirmation_draft: ConfirmationDraftResponse | None = None
    pending_action_id: str | None = None
    action_type: Literal['leave_request', 'hr_ticket'] | None = None
    expires_at: UtcDatetime | None = None
    structured_result: dict[str, Any] | list[dict[str, Any]] | None = None


class AssistantConfirmRequest(CamelModel):
    """Strictly accepts only action/draft reference and confirmation boolean — never payload overrides."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra='forbid',
    )

    draft_id: str | None = Field(default=None, min_length=1, max_length=64)
    action_id: str | None = Field(default=None, min_length=1, max_length=64)
    conversation_id: str | None = Field(default=None, max_length=120)
    confirmed: bool = True

    @model_validator(mode='after')
    def ensure_identifier_present(self) -> 'AssistantConfirmRequest':
        resolved = (self.action_id or self.draft_id or '').strip()
        if not resolved:
            raise ValueError('Either actionId or draftId must be provided.')
        return self

    @property
    def target_action_id(self) -> str:
        return (self.action_id or self.draft_id or '').strip()


class AssistantConfirmResponse(CamelModel):
    id: str
    role: Literal['assistant'] = 'assistant'
    answer: str
    content: str
    timestamp: UtcDatetime
    response_type: Literal['completed_action', 'cancelled_action'] = 'completed_action'
    draft_id: str
    action_id: str
    action_status: Literal['Executed', 'Cancelled']
    draft_status: Literal['confirmed', 'cancelled']
    action_type: Literal['leave_request', 'hr_ticket']
    created_record_id: str | None = None
    tool_execution: AgentToolExecutionResponse
    structured_result: dict[str, Any] | None = None


class ConversationCreateRequest(CamelModel):
    title: str | None = Field(default=None, max_length=120)


class ConversationSummaryResponse(CamelModel):
    id: str
    title: str
    created_at: UtcDatetime
    updated_at: UtcDatetime
    message_count: int = 0


class ConversationMessageResponse(CamelModel):
    id: str
    role: Literal['user', 'assistant']
    content: str
    timestamp: UtcDatetime
    response_type: AssistantResponseType | Literal['cancelled_action'] | None = None
    citations: list[SourceCitationResponse] = []
    used_knowledge_base: bool = False
    retrieval_status: (
        Literal['success', 'no_relevant_information', 'empty_knowledge_base'] | None
    ) = None
    is_fallback_notice: bool = False
    tool_execution: AgentToolExecutionResponse | None = None
    confirmation_draft: ConfirmationDraftResponse | None = None
    pending_action_id: str | None = None
    action_type: Literal['leave_request', 'hr_ticket'] | None = None
    expires_at: UtcDatetime | None = None
    structured_result: dict[str, Any] | list[dict[str, Any]] | None = None
    created_record_id: str | None = None


class ConversationDetailResponse(CamelModel):
    id: str
    title: str
    created_at: UtcDatetime
    updated_at: UtcDatetime
    messages: list[ConversationMessageResponse] = []


class ConversationDeleteResponse(CamelModel):
    deleted_id: str
    cancelled_pending_actions: int = 0
    message: str
