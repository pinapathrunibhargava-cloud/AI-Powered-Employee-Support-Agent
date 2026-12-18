from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
import json
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from sqlalchemy import update
from sqlalchemy.orm import Session

from core.config import get_settings
from core.exceptions import AppError, BusinessRuleError
from models.agent import PendingActionStatus, PendingActionType, PendingAgentAction
from models.employee import Employee
from models.leave import LeaveStatus, LeaveType
from models.ticket import TicketCategory, TicketPriority, TicketStatus
from schemas.assistant import (
    AuthorizedToolName,
    ConfirmationDraftFieldResponse,
    ConfirmationDraftResponse,
)
from schemas.leave import LeaveRequestCreate
from schemas.ticket import TicketCreateRequest
from services import employee_service, leave_service, ticket_service

AUTHORIZED_TOOL_NAMES: tuple[AuthorizedToolName, ...] = (
    'check_leave_balance',
    'submit_leave_request',
    'create_hr_support_ticket',
    'get_leave_request_status',
    'get_hr_ticket_status',
)

READ_ONLY_TOOLS = frozenset(
    {'check_leave_balance', 'get_leave_request_status', 'get_hr_ticket_status'}
)
WRITE_TOOLS = frozenset({'submit_leave_request', 'create_hr_support_ticket'})

_LEAVE_TYPE_ALIASES = {
    'annual': LeaveType.ANNUAL,
    'annual leave': LeaveType.ANNUAL,
    'sick': LeaveType.SICK,
    'sick leave': LeaveType.SICK,
    'casual': LeaveType.CASUAL,
    'casual leave': LeaveType.CASUAL,
}

_PRIORITY_ALIASES = {
    'low': TicketPriority.LOW,
    'medium': TicketPriority.MEDIUM,
    'high': TicketPriority.HIGH,
}

_TICKET_CATEGORY_ALIASES = {
    cat.value.lower(): cat for cat in TicketCategory
}


class ToolArgumentError(BusinessRuleError):
    """Raised when LLM-supplied arguments fail strict schema or business validation."""


class UnauthorizedToolError(AppError):
    """Raised when the LLM attempts to invoke an unregistered or forbidden tool."""

    def __init__(self, tool_name: str) -> None:
        super().__init__(
            message=f'Tool "{tool_name}" is not authorized for execution.',
            status_code=403,
        )


class CheckLeaveBalanceArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')


class SubmitLeaveRequestArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')

    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=1000)

    @field_validator('leave_type', mode='before')
    @classmethod
    def normalize_leave_type(cls, value: Any) -> Any:
        if isinstance(value, str):
            normalized = _LEAVE_TYPE_ALIASES.get(value.strip().lower())
            if normalized is not None:
                return normalized
        return value

    @field_validator('reason', mode='before')
    @classmethod
    def strip_reason(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned.lower() in {'tbd', 'n/a', 'na', 'none', 'pending'}:
                raise ValueError('Please provide an actual reason for the leave request.')
            return cleaned
        return value

    @model_validator(mode='after')
    def check_dates(self) -> 'SubmitLeaveRequestArgs':
        if self.end_date < self.start_date:
            raise ValueError('end_date cannot be earlier than start_date.')
        return self


class CreateHRTicketArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')

    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=2000)
    category: TicketCategory
    priority: TicketPriority = TicketPriority.MEDIUM

    @field_validator('category', mode='before')
    @classmethod
    def normalize_category(cls, value: Any) -> Any:
        if isinstance(value, str):
            matched = _TICKET_CATEGORY_ALIASES.get(value.strip().lower())
            if matched is not None:
                return matched
        return value

    @field_validator('priority', mode='before')
    @classmethod
    def normalize_priority(cls, value: Any) -> Any:
        if isinstance(value, str):
            matched = _PRIORITY_ALIASES.get(value.strip().lower())
            if matched is not None:
                return matched
        return value

    @field_validator('subject', 'description', mode='before')
    @classmethod
    def strip_text(cls, value: Any) -> Any:
        return value.strip() if isinstance(value, str) else value


class GetLeaveStatusArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')

    request_id: str | None = Field(default=None, max_length=36)
    status_filter: LeaveStatus | None = None

    @field_validator('request_id', mode='before')
    @classmethod
    def clean_request_id(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator('status_filter', mode='before')
    @classmethod
    def clean_status(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip().title()
            return cleaned or None
        return value


class GetHRTicketStatusArgs(BaseModel):
    model_config = ConfigDict(extra='forbid')

    ticket_id: str | None = Field(default=None, max_length=36)
    status_filter: TicketStatus | None = None

    @field_validator('ticket_id', mode='before')
    @classmethod
    def clean_ticket_id(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator('status_filter', mode='before')
    @classmethod
    def clean_ticket_status(cls, value: Any) -> Any:
        if isinstance(value, str):
            mapping = {
                'open': TicketStatus.OPEN,
                'in progress': TicketStatus.IN_PROGRESS,
                'in_progress': TicketStatus.IN_PROGRESS,
                'resolved': TicketStatus.RESOLVED,
                'closed': TicketStatus.CLOSED,
            }
            matched = mapping.get(value.strip().lower())
            if matched is not None:
                return matched
            return value.strip() or None
        return value


GROQ_AGENT_TOOLS: list[dict[str, Any]] = [
    {
        'type': 'function',
        'function': {
            'name': 'check_leave_balance',
            'description': (
                "Retrieve the currently authenticated employee's leave entitlements and remaining days "
                '(Annual, Sick, Casual, and total entitlement). Takes no parameters.'
            ),
            'parameters': {
                'type': 'object',
                'properties': {},
                'additionalProperties': False,
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'submit_leave_request',
            'description': (
                'Prepare a leave request confirmation draft for the authenticated employee. '
                'ONLY call this after the employee has explicitly provided ALL four required fields: '
                'leave_type, start_date (YYYY-MM-DD), end_date (YYYY-MM-DD), and reason. '
                'Do not guess or invent missing details.'
            ),
            'parameters': {
                'type': 'object',
                'properties': {
                    'leave_type': {
                        'type': 'string',
                        'enum': ['Annual Leave', 'Sick Leave', 'Casual Leave'],
                    },
                    'start_date': {
                        'type': 'string',
                        'description': 'Start date in YYYY-MM-DD format.',
                    },
                    'end_date': {
                        'type': 'string',
                        'description': 'End date in YYYY-MM-DD format (must be >= start_date).',
                    },
                    'reason': {
                        'type': 'string',
                        'description': 'Employee-stated reason for leave (minimum 3 characters).',
                    },
                },
                'required': ['leave_type', 'start_date', 'end_date', 'reason'],
                'additionalProperties': False,
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'create_hr_support_ticket',
            'description': (
                'Prepare an HR support ticket confirmation draft for the authenticated employee. '
                'ONLY call this after collecting ALL required fields: subject, description, category, and priority. '
                'Supports HR support tickets only.'
            ),
            'parameters': {
                'type': 'object',
                'properties': {
                    'subject': {
                        'type': 'string',
                        'description': 'Concise ticket summary (minimum 3 characters).',
                    },
                    'description': {
                        'type': 'string',
                        'description': 'Detailed description of the HR inquiry (minimum 5 characters).',
                    },
                    'category': {
                        'type': 'string',
                        'enum': [
                            'Payroll & Benefits',
                            'Leave & Attendance',
                            'Policy Clarification',
                            'Onboarding & Access',
                            'Workplace & HR Operations',
                        ],
                    },
                    'priority': {
                        'type': 'string',
                        'enum': ['Low', 'Medium', 'High'],
                    },
                },
                'required': ['subject', 'description', 'category', 'priority'],
                'additionalProperties': False,
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'get_leave_request_status',
            'description': (
                "Retrieve the authenticated employee's own submitted leave requests, statuses, dates, days, and HR decision notes."
            ),
            'parameters': {
                'type': 'object',
                'properties': {
                    'request_id': {
                        'type': ['string', 'null'],
                        'description': 'Optional leave request ID (e.g., LR-2026-041), or null to list all.',
                    },
                    'status_filter': {
                        'type': ['string', 'null'],
                        'description': 'Optional status filter (Pending, Approved, or Rejected), or null for all statuses.',
                    },
                },
                'additionalProperties': False,
            },
        },
    },
    {
        'type': 'function',
        'function': {
            'name': 'get_hr_ticket_status',
            'description': (
                "Retrieve the authenticated employee's own HR support tickets, priorities, statuses, resolution comments, and updates."
            ),
            'parameters': {
                'type': 'object',
                'properties': {
                    'ticket_id': {
                        'type': ['string', 'null'],
                        'description': 'Optional HR ticket ID (e.g., TKT-2026-108), or null to list all.',
                    },
                    'status_filter': {
                        'type': ['string', 'null'],
                        'description': 'Optional status filter (Open, In Progress, Resolved, or Closed), or null for all statuses.',
                    },
                },
                'additionalProperties': False,
            },
        },
    },
]


@dataclass(frozen=True)
class ReadOnlyToolOutput:
    tool_name: AuthorizedToolName
    summary: str
    structured_result: dict[str, Any]


@dataclass(frozen=True)
class PreparedPendingAction:
    action: PendingAgentAction
    draft: ConfirmationDraftResponse
    tool_name: AuthorizedToolName
    summary: str
    human_summary_text: str


def _parse_json_arguments(raw_args_json: str) -> dict[str, Any]:
    if not raw_args_json or not raw_args_json.strip():
        return {}
    try:
        parsed = json.loads(raw_args_json)
    except json.JSONDecodeError as exc:
        raise ToolArgumentError(
            f'Malformed tool argument JSON received from model: {exc.msg}.'
        ) from exc
    if not isinstance(parsed, dict):
        raise ToolArgumentError('Tool arguments must be a JSON object.')
    return parsed


def _format_validation_error(exc: ValidationError) -> str:
    first = exc.errors()[0] if exc.errors() else None
    if not first:
        return 'Invalid tool arguments.'
    loc = '.'.join(str(part) for part in first.get('loc', []))
    msg = first.get('msg', 'Invalid field.')
    return f'{loc}: {msg}' if loc else msg


def compute_action_hmac(
    action_id: str,
    employee_id: str,
    action_type: PendingActionType,
    tool_name: str,
    canonical_payload_json: str,
    expires_at: datetime,
) -> str:
    """Compute server-side HMAC-SHA256 integrity tag over immutable pending action state."""
    settings = get_settings()
    exp_ts = int(
        (
            expires_at.replace(tzinfo=timezone.utc)
            if expires_at.tzinfo is None
            else expires_at.astimezone(timezone.utc)
        ).timestamp()
    )
    message = (
        f'{action_id}|{employee_id}|{action_type.value}|{tool_name}|'
        f'{canonical_payload_json}|{exp_ts}'
    )
    return hmac.new(
        settings.agent_action_signing_secret.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()


def verify_action_hmac(action: PendingAgentAction) -> bool:
    expected = compute_action_hmac(
        action_id=action.id,
        employee_id=action.employee_id,
        action_type=action.action_type,
        tool_name=action.tool_name,
        canonical_payload_json=action.payload_json,
        expires_at=action.expires_at,
    )
    return hmac.compare_digest(expected, action.payload_hmac)


def execute_read_only_tool(
    db: Session,
    current_user: Employee,
    tool_name: str,
    raw_args_json: str,
) -> ReadOnlyToolOutput:
    """Validate arguments and execute one of the three authorized read-only tools."""
    if tool_name not in READ_ONLY_TOOLS:
        raise UnauthorizedToolError(tool_name)

    raw_dict = _parse_json_arguments(raw_args_json)

    if tool_name == 'check_leave_balance':
        try:
            CheckLeaveBalanceArgs.model_validate(raw_dict)
        except ValidationError as exc:
            raise ToolArgumentError(_format_validation_error(exc)) from exc

        bal = employee_service.get_employee_balance(db, current_user.id)
        total_remaining = bal.annual_remaining + bal.sick_remaining + bal.casual_remaining
        structured = {
            **bal.model_dump(by_alias=True),
            'totalRemaining': total_remaining,
        }
        return ReadOnlyToolOutput(
            tool_name='check_leave_balance',
            summary=(
                f'Retrieved leave balances ({total_remaining} of {bal.total_entitlement} days remaining)'
            ),
            structured_result=structured,
        )

    if tool_name == 'get_leave_request_status':
        try:
            args = GetLeaveStatusArgs.model_validate(raw_dict)
        except ValidationError as exc:
            raise ToolArgumentError(_format_validation_error(exc)) from exc

        if args.request_id:
            req = leave_service.get_employee_leave_request(
                db, current_user.id, args.request_id
            )
            item = json.loads(req.model_dump_json(by_alias=True))
            return ReadOnlyToolOutput(
                tool_name='get_leave_request_status',
                summary=f'Retrieved status for leave request {req.id}: {req.status.value}',
                structured_result={'request': item, 'count': 1},
            )

        rows = leave_service.list_employee_leave_requests(db, current_user.id)
        if args.status_filter is not None:
            rows = [r for r in rows if r.status == args.status_filter]
        items = [json.loads(r.model_dump_json(by_alias=True)) for r in rows[:10]]
        return ReadOnlyToolOutput(
            tool_name='get_leave_request_status',
            summary=f'Retrieved {len(items)} leave request(s) for authenticated employee',
            structured_result={'requests': items, 'count': len(items)},
        )

    # get_hr_ticket_status
    try:
        args = GetHRTicketStatusArgs.model_validate(raw_dict)
    except ValidationError as exc:
        raise ToolArgumentError(_format_validation_error(exc)) from exc

    if args.ticket_id:
        tkt = ticket_service.get_employee_ticket(db, current_user.id, args.ticket_id)
        comments = ticket_service.list_ticket_comments(
            db, current_user, args.ticket_id
        )
        return ReadOnlyToolOutput(
            tool_name='get_hr_ticket_status',
            summary=f'Retrieved status for HR ticket {tkt.id}: {tkt.status.value}',
            structured_result={
                'ticket': json.loads(tkt.model_dump_json(by_alias=True)),
                'updates': [
                    json.loads(c.model_dump_json(by_alias=True)) for c in comments
                ],
                'count': 1,
            },
        )

    tickets = ticket_service.list_employee_tickets(db, current_user.id)
    if args.status_filter is not None:
        tickets = [t for t in tickets if t.status == args.status_filter]
    items = [json.loads(t.model_dump_json(by_alias=True)) for t in tickets[:10]]
    return ReadOnlyToolOutput(
        tool_name='get_hr_ticket_status',
        summary=f'Retrieved {len(items)} HR support ticket(s) for authenticated employee',
        structured_result={'tickets': items, 'count': len(items)},
    )


def prepare_write_action_draft(
    db: Session,
    current_user: Employee,
    conversation_id: str | None,
    tool_name: str,
    raw_args_json: str,
) -> PreparedPendingAction:
    """Validate write arguments, dry-run business rules, and store an expiring HMAC-signed PendingAgentAction."""
    if tool_name not in WRITE_TOOLS:
        raise UnauthorizedToolError(tool_name)

    raw_dict = _parse_json_arguments(raw_args_json)
    settings = get_settings()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    expires_at = now + timedelta(minutes=max(1, settings.agent_confirmation_ttl_minutes))
    action_id = f'ACT-{uuid.uuid4().hex[:12].upper()}'

    if tool_name == 'submit_leave_request':
        try:
            args = SubmitLeaveRequestArgs.model_validate(raw_dict)
        except ValidationError as exc:
            raise ToolArgumentError(_format_validation_error(exc)) from exc

        leave_payload = LeaveRequestCreate(
            leave_type=args.leave_type,
            start_date=args.start_date,
            end_date=args.end_date,
            reason=args.reason,
        )
        days = leave_service.validate_leave_submission(db, current_user.id, leave_payload)

        canonical_payload = json.dumps(
            {
                'leaveType': args.leave_type.value,
                'startDate': args.start_date.isoformat(),
                'endDate': args.end_date.isoformat(),
                'reason': args.reason.strip(),
            },
            sort_keys=True,
            separators=(',', ':'),
        )
        action_type = PendingActionType.LEAVE_REQUEST
        fields = [
            ConfirmationDraftFieldResponse(
                label='Leave Type', value=args.leave_type.value
            ),
            ConfirmationDraftFieldResponse(
                label='Start Date', value=args.start_date.isoformat()
            ),
            ConfirmationDraftFieldResponse(
                label='End Date', value=args.end_date.isoformat()
            ),
            ConfirmationDraftFieldResponse(
                label='Duration', value=f'{days} day{"s" if days != 1 else ""}'
            ),
            ConfirmationDraftFieldResponse(label='Reason', value=args.reason.strip()),
        ]
        draft_title = 'Leave Request Confirmation'
        tool_summary = (
            f'Prepared {args.leave_type.value} request ({days} day(s)) — awaiting explicit confirmation'
        )
        human_text = (
            'Please review your prepared leave request summary below:\n\n'
            f'- **Leave Type:** {args.leave_type.value}\n'
            f'- **Dates:** {args.start_date.isoformat()} to {args.end_date.isoformat()} ({days} day{"s" if days != 1 else ""})\n'
            f'- **Reason:** {args.reason.strip()}\n\n'
            'Would you like me to submit this leave request? Nothing has been created yet.'
        )
    else:
        try:
            args = CreateHRTicketArgs.model_validate(raw_dict)
        except ValidationError as exc:
            raise ToolArgumentError(_format_validation_error(exc)) from exc

        # Instantiate TicketCreateRequest to verify shared schema invariants
        TicketCreateRequest(
            category=args.category,
            subject=args.subject,
            description=args.description,
            priority=args.priority,
        )

        canonical_payload = json.dumps(
            {
                'subject': args.subject.strip(),
                'description': args.description.strip(),
                'category': args.category.value,
                'priority': args.priority.value,
            },
            sort_keys=True,
            separators=(',', ':'),
        )
        action_type = PendingActionType.HR_TICKET
        fields = [
            ConfirmationDraftFieldResponse(
                label='Category', value=args.category.value
            ),
            ConfirmationDraftFieldResponse(
                label='Priority', value=args.priority.value
            ),
            ConfirmationDraftFieldResponse(label='Subject', value=args.subject.strip()),
            ConfirmationDraftFieldResponse(
                label='Description', value=args.description.strip()
            ),
        ]
        draft_title = 'HR Support Ticket Confirmation'
        tool_summary = (
            f'Prepared {args.priority.value}-priority HR ticket draft ({args.category.value}) — awaiting explicit confirmation'
        )
        human_text = (
            'Please review your prepared HR support ticket summary below:\n\n'
            f'- **Category:** {args.category.value}\n'
            f'- **Priority:** {args.priority.value}\n'
            f'- **Subject:** {args.subject.strip()}\n'
            f'- **Description:** {args.description.strip()}\n\n'
            'Would you like me to create this HR support ticket? Nothing has been created yet.'
        )

    # Supersede earlier pending drafts of the same action_type in the same conversation so altered details invalidate old drafts
    if conversation_id:
        db.execute(
            update(PendingAgentAction)
            .where(
                PendingAgentAction.employee_id == current_user.id,
                PendingAgentAction.conversation_id == conversation_id,
                PendingAgentAction.action_type == action_type,
                PendingAgentAction.status == PendingActionStatus.PENDING,
            )
            .values(status=PendingActionStatus.CANCELLED, updated_at=now)
        )

    payload_hmac = compute_action_hmac(
        action_id=action_id,
        employee_id=current_user.id,
        action_type=action_type,
        tool_name=tool_name,
        canonical_payload_json=canonical_payload,
        expires_at=expires_at,
    )
    summary_fields_json = json.dumps([f.model_dump() for f in fields])

    record = PendingAgentAction(
        id=action_id,
        employee_id=current_user.id,
        conversation_id=conversation_id,
        tool_name=tool_name,
        action_type=action_type,
        payload_json=canonical_payload,
        payload_hmac=payload_hmac,
        summary_fields_json=summary_fields_json,
        status=PendingActionStatus.PENDING,
        expires_at=expires_at,
        created_at=now,
        updated_at=now,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    utc_expires_at = (
        record.expires_at.replace(tzinfo=timezone.utc)
        if record.expires_at.tzinfo is None
        else record.expires_at.astimezone(timezone.utc)
    )
    draft = ConfirmationDraftResponse(
        id=record.id,
        action_type=action_type.value,
        status='pending',
        title=draft_title,
        fields=fields,
        expires_at=utc_expires_at,
    )
    return PreparedPendingAction(
        action=record,
        draft=draft,
        tool_name=tool_name,  # type: ignore[arg-type]
        summary=tool_summary,
        human_summary_text=human_text,
    )
