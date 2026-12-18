from datetime import datetime

from pydantic import Field

from models.ticket import TicketCategory, TicketPriority, TicketStatus
from schemas.common import CamelModel


class TicketCreateRequest(CamelModel):
    category: TicketCategory
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=2000)
    priority: TicketPriority = TicketPriority.MEDIUM


class TicketUpdateRequest(CamelModel):
    status: TicketStatus
    resolution_comment: str | None = Field(default=None, max_length=2000)


class TicketCommentCreateRequest(CamelModel):
    comment: str = Field(min_length=1, max_length=2000)
    is_resolution: bool = False


class TicketCommentResponse(CamelModel):
    id: str
    ticket_id: str
    author_id: str
    author_name: str
    author_role: str
    comment: str
    is_resolution: bool
    created_at: datetime


class HRTicketResponse(CamelModel):
    id: str
    employee_id: str
    employee_name: str
    department: str
    category: TicketCategory
    subject: str
    description: str
    priority: TicketPriority
    status: TicketStatus
    created_at: datetime
    updated_at: datetime
    assigned_to: str | None = None
    resolution_comment: str | None = None
