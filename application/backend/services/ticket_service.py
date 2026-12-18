from datetime import datetime, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from core.exceptions import AuthorizationError, ResourceNotFoundError
from models.employee import Employee, UserRole
from models.ticket import HRTicket, TicketComment, TicketStatus
from schemas.ticket import (
    HRTicketResponse,
    TicketCommentCreateRequest,
    TicketCommentResponse,
    TicketCreateRequest,
    TicketUpdateRequest,
)


def _to_ticket_response(ticket: HRTicket) -> HRTicketResponse:
    return HRTicketResponse(
        id=ticket.id,
        employee_id=ticket.employee_id,
        employee_name=ticket.employee.full_name if ticket.employee else '',
        department=ticket.employee.department if ticket.employee else '',
        category=ticket.category,
        subject=ticket.subject,
        description=ticket.description,
        priority=ticket.priority,
        status=ticket.status,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        assigned_to=ticket.assigned_hr.full_name if ticket.assigned_hr else None,
        resolution_comment=ticket.resolution_comments,
    )


def _to_comment_response(comment: TicketComment) -> TicketCommentResponse:
    return TicketCommentResponse(
        id=comment.id,
        ticket_id=comment.ticket_id,
        author_id=comment.author_id,
        author_name=comment.author.full_name if comment.author else '',
        author_role=comment.author.role.value if comment.author else 'employee',
        comment=comment.comment,
        is_resolution=comment.is_resolution,
        created_at=comment.created_at,
    )


def list_employee_tickets(db: Session, employee_id: str) -> list[HRTicketResponse]:
    rows = db.scalars(
        select(HRTicket)
        .options(
            joinedload(HRTicket.employee),
            joinedload(HRTicket.assigned_hr),
        )
        .where(HRTicket.employee_id == employee_id)
        .order_by(HRTicket.updated_at.desc())
    ).all()
    return [_to_ticket_response(row) for row in rows]


def get_employee_ticket(
    db: Session, employee_id: str, ticket_id: str
) -> HRTicketResponse:
    row = db.scalar(
        select(HRTicket)
        .options(
            joinedload(HRTicket.employee),
            joinedload(HRTicket.assigned_hr),
        )
        .where(HRTicket.id == ticket_id)
    )
    if row is None:
        raise ResourceNotFoundError('HR support ticket not found.')
    if row.employee_id != employee_id:
        raise AuthorizationError('You can only access your own HR support tickets.')
    return _to_ticket_response(row)


def create_ticket(
    db: Session,
    employee: Employee,
    payload: TicketCreateRequest,
    commit: bool = True,
) -> HRTicketResponse:
    now = datetime.now(timezone.utc)
    ticket_id = f'TKT-{now.year}-{uuid.uuid4().hex[:6].upper()}'
    ticket = HRTicket(
        id=ticket_id,
        employee_id=employee.id,
        category=payload.category,
        subject=payload.subject.strip(),
        description=payload.description.strip(),
        priority=payload.priority,
        status=TicketStatus.OPEN,
        created_at=now,
        updated_at=now,
    )
    db.add(ticket)
    if not commit:
        db.flush()
        ticket.employee = employee
        return _to_ticket_response(ticket)

    db.commit()

    loaded = db.scalar(
        select(HRTicket)
        .options(
            joinedload(HRTicket.employee),
            joinedload(HRTicket.assigned_hr),
        )
        .where(HRTicket.id == ticket.id)
    )
    assert loaded is not None
    return _to_ticket_response(loaded)


def list_all_tickets(
    db: Session, status_filter: TicketStatus | None = None
) -> list[HRTicketResponse]:
    stmt = (
        select(HRTicket)
        .options(
            joinedload(HRTicket.employee),
            joinedload(HRTicket.assigned_hr),
        )
        .order_by(HRTicket.updated_at.desc())
    )
    if status_filter is not None:
        stmt = stmt.where(HRTicket.status == status_filter)
    rows = db.scalars(stmt).all()
    return [_to_ticket_response(row) for row in rows]


def update_ticket(
    db: Session,
    hr_user: Employee,
    ticket_id: str,
    payload: TicketUpdateRequest,
) -> HRTicketResponse:
    ticket = db.scalar(
        select(HRTicket)
        .options(
            joinedload(HRTicket.employee),
            joinedload(HRTicket.assigned_hr),
        )
        .where(HRTicket.id == ticket_id)
    )
    if ticket is None:
        raise ResourceNotFoundError('HR support ticket not found.')

    now = datetime.now(timezone.utc)
    ticket.status = payload.status
    ticket.assigned_hr_id = hr_user.id
    ticket.updated_at = now

    cleaned_comment = (
        payload.resolution_comment.strip() if payload.resolution_comment else None
    )
    if cleaned_comment:
        ticket.resolution_comments = cleaned_comment
        db.add(
            TicketComment(
                id=str(uuid.uuid4()),
                ticket_id=ticket.id,
                author_id=hr_user.id,
                comment=cleaned_comment,
                is_resolution=payload.status
                in (TicketStatus.RESOLVED, TicketStatus.CLOSED),
                created_at=now,
            )
        )

    db.commit()

    updated = db.scalar(
        select(HRTicket)
        .options(
            joinedload(HRTicket.employee),
            joinedload(HRTicket.assigned_hr),
        )
        .where(HRTicket.id == ticket.id)
    )
    assert updated is not None
    return _to_ticket_response(updated)


def list_ticket_comments(
    db: Session, current_user: Employee, ticket_id: str
) -> list[TicketCommentResponse]:
    ticket = db.scalar(select(HRTicket).where(HRTicket.id == ticket_id))
    if ticket is None:
        raise ResourceNotFoundError('HR support ticket not found.')

    if current_user.role != UserRole.HR and ticket.employee_id != current_user.id:
        raise AuthorizationError('You do not have permission to view these comments.')

    rows = db.scalars(
        select(TicketComment)
        .options(joinedload(TicketComment.author))
        .where(TicketComment.ticket_id == ticket_id)
        .order_by(TicketComment.created_at.asc())
    ).all()
    return [_to_comment_response(row) for row in rows]


def add_ticket_comment(
    db: Session,
    current_user: Employee,
    ticket_id: str,
    payload: TicketCommentCreateRequest,
) -> TicketCommentResponse:
    ticket = db.scalar(select(HRTicket).where(HRTicket.id == ticket_id))
    if ticket is None:
        raise ResourceNotFoundError('HR support ticket not found.')

    if current_user.role != UserRole.HR and ticket.employee_id != current_user.id:
        raise AuthorizationError('You do not have permission to comment on this ticket.')

    is_resolution = (
        payload.is_resolution if current_user.role == UserRole.HR else False
    )
    now = datetime.now(timezone.utc)
    entry = TicketComment(
        id=str(uuid.uuid4()),
        ticket_id=ticket.id,
        author_id=current_user.id,
        comment=payload.comment.strip(),
        is_resolution=is_resolution,
        created_at=now,
    )
    if is_resolution:
        ticket.resolution_comments = entry.comment
    ticket.updated_at = now
    db.add(entry)
    db.commit()

    loaded = db.scalar(
        select(TicketComment)
        .options(joinedload(TicketComment.author))
        .where(TicketComment.id == entry.id)
    )
    assert loaded is not None
    return _to_comment_response(loaded)
