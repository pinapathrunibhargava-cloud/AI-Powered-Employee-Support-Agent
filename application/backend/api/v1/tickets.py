from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from api.deps import require_employee, require_hr
from db.session import get_db
from models.employee import Employee
from models.ticket import TicketStatus
from schemas.ticket import (
    HRTicketResponse,
    TicketCommentCreateRequest,
    TicketCommentResponse,
    TicketCreateRequest,
    TicketUpdateRequest,
)
from services import ticket_service

employee_ticket_router = APIRouter(
    prefix='/employee/tickets', tags=['Employee Support Tickets']
)
hr_ticket_router = APIRouter(
    prefix='/hr/tickets', tags=['HR Ticket Management']
)


@employee_ticket_router.get('', response_model=list[HRTicketResponse])
def list_my_tickets(
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> list[HRTicketResponse]:
    """List HR support tickets created by the authenticated employee."""
    return ticket_service.list_employee_tickets(db, current_user.id)


@employee_ticket_router.post(
    '',
    response_model=HRTicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_my_ticket(
    payload: TicketCreateRequest,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> HRTicketResponse:
    """Create a new Open HR support ticket for the authenticated employee."""
    return ticket_service.create_ticket(db, current_user, payload)


@employee_ticket_router.get('/{ticket_id}', response_model=HRTicketResponse)
def get_my_ticket(
    ticket_id: str,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> HRTicketResponse:
    """Retrieve a single HR ticket owned by the authenticated employee."""
    return ticket_service.get_employee_ticket(db, current_user.id, ticket_id)


@employee_ticket_router.get(
    '/{ticket_id}/comments', response_model=list[TicketCommentResponse]
)
def list_my_ticket_comments(
    ticket_id: str,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> list[TicketCommentResponse]:
    """List comments on a ticket owned by the authenticated employee."""
    return ticket_service.list_ticket_comments(db, current_user, ticket_id)


@employee_ticket_router.post(
    '/{ticket_id}/comments',
    response_model=TicketCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_my_ticket_comment(
    ticket_id: str,
    payload: TicketCommentCreateRequest,
    current_user: Employee = Depends(require_employee),
    db: Session = Depends(get_db),
) -> TicketCommentResponse:
    """Add a follow-up comment on a ticket owned by the authenticated employee."""
    return ticket_service.add_ticket_comment(db, current_user, ticket_id, payload)


@hr_ticket_router.get('', response_model=list[HRTicketResponse])
def list_all_tickets(
    status_filter: TicketStatus | None = Query(default=None, alias='status'),
    _: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> list[HRTicketResponse]:
    """List all employee-raised HR support tickets (HR-only)."""
    return ticket_service.list_all_tickets(db, status_filter)


@hr_ticket_router.patch('/{ticket_id}', response_model=HRTicketResponse)
def update_ticket(
    ticket_id: str,
    payload: TicketUpdateRequest,
    hr_user: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> HRTicketResponse:
    """Update ticket status and optional resolution comment (HR-only)."""
    return ticket_service.update_ticket(db, hr_user, ticket_id, payload)


@hr_ticket_router.get(
    '/{ticket_id}/comments', response_model=list[TicketCommentResponse]
)
def list_hr_ticket_comments(
    ticket_id: str,
    hr_user: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> list[TicketCommentResponse]:
    """List comments on any HR ticket (HR-only)."""
    return ticket_service.list_ticket_comments(db, hr_user, ticket_id)


@hr_ticket_router.post(
    '/{ticket_id}/comments',
    response_model=TicketCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_hr_ticket_comment(
    ticket_id: str,
    payload: TicketCommentCreateRequest,
    hr_user: Employee = Depends(require_hr),
    db: Session = Depends(get_db),
) -> TicketCommentResponse:
    """Add an HR comment or resolution update to any ticket (HR-only)."""
    return ticket_service.add_ticket_comment(db, hr_user, ticket_id, payload)
