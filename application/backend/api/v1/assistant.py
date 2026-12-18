from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.orm import Session

from api.deps import require_employee
from db.session import get_db
from models.employee import Employee
from schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantConfirmRequest,
    AssistantConfirmResponse,
    ConversationCreateRequest,
    ConversationDeleteResponse,
    ConversationDetailResponse,
    ConversationSummaryResponse,
    ModuleStatusResponse,
)
from services import conversation_service
from services.agent_service import (
    cancel_pending_action,
    confirm_pending_action,
    run_assistant_turn,
)

router = APIRouter(prefix='/assistant', tags=['AI Assistant (RAG & Agent)'])


@router.get('/status', response_model=ModuleStatusResponse)
def assistant_status(_: Employee = Depends(require_employee)) -> ModuleStatusResponse:
    """Report readiness for the grounded RAG & controlled AI Agent Assistant."""
    return ModuleStatusResponse(
        module='ai-assistant',
        status='rag_and_agent_enabled',
        detail='Semantic RAG retrieval, Groq tool calling, persistent conversations, and atomic confirmation workflows are active.',
    )


@router.get('/conversations', response_model=list[ConversationSummaryResponse])
def get_conversations(
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> list[ConversationSummaryResponse]:
    """List server-persisted conversations owned by the authenticated employee."""
    return conversation_service.list_employee_conversations(db, current_user.id)


@router.post(
    '/conversations',
    response_model=ConversationDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    payload: ConversationCreateRequest | None = Body(default=None),
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    """Create a new server-persisted conversation owned by the authenticated employee."""
    return conversation_service.create_conversation(
        db=db,
        employee=current_user,
        title=payload.title if payload else None,
    )


@router.get(
    '/conversations/{conversation_id}',
    response_model=ConversationDetailResponse,
)
def get_conversation_detail(
    conversation_id: str,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    """Retrieve an employee-owned conversation with chronological messages and hydrated action states."""
    return conversation_service.get_conversation_detail(
        db=db,
        employee_id=current_user.id,
        conversation_id=conversation_id,
    )


@router.delete(
    '/conversations/{conversation_id}',
    response_model=ConversationDeleteResponse,
)
def delete_conversation(
    conversation_id: str,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> ConversationDeleteResponse:
    """Safely cancel pending actions and delete an employee-owned conversation and its messages."""
    return conversation_service.delete_conversation(
        db=db,
        employee_id=current_user.id,
        conversation_id=conversation_id,
    )


@router.post('/chat', response_model=AssistantChatResponse)
def chat_with_assistant(
    payload: AssistantChatRequest,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> AssistantChatResponse:
    """Handle an employee turn via hybrid ChromaDB RAG retrieval and authorized Groq tool orchestration."""
    return run_assistant_turn(
        db=db,
        current_user=current_user,
        question=payload.message,
        conversation_id=payload.conversation_id,
        category=payload.category,
        history=payload.history,
    )


@router.post('/confirm', response_model=AssistantConfirmResponse)
def confirm_assistant_action(
    payload: AssistantConfirmRequest,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> AssistantConfirmResponse:
    """Atomically execute or cancel an employee-owned PendingAgentAction after HMAC and TTL verification."""
    return confirm_pending_action(
        db=db,
        current_user=current_user,
        action_id=payload.target_action_id,
        confirmed=payload.confirmed,
    )


@router.post('/actions/{action_id}/cancel', response_model=AssistantConfirmResponse)
def cancel_assistant_action(
    action_id: str,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> AssistantConfirmResponse:
    """Explicitly cancel a PendingAgentAction belonging to the authenticated employee."""
    return cancel_pending_action(
        db=db,
        current_user=current_user,
        action_id=action_id,
    )
