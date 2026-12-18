from datetime import date, datetime, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import get_settings
from core.security import hash_password
from models.employee import AccountStatus, Employee, UserRole
from models.leave import LeaveBalance, LeaveRequest, LeaveStatus, LeaveType
from models.ticket import (
    HRTicket,
    TicketCategory,
    TicketComment,
    TicketPriority,
    TicketStatus,
)

# Predefined demonstration accounts (development/demo seeding only)
SEED_ACCOUNTS = [
    {
        'id': 'emp-1042',
        'employee_code': 'EMP-1042',
        'full_name': 'Arun Kumar',
        'email': 'arun.kumar@acme-enterprise.demo',
        'plain_password': 'Employee@2026',
        'department': 'Engineering',
        'title': 'Software Engineer',
        'location': 'Bengaluru, IN',
        'joined_date': date(2024, 3, 11),
        'role': UserRole.EMPLOYEE,
        'balance': {'annual_used': 2, 'sick_used': 1, 'casual_used': 0},
    },
    {
        'id': 'emp-1089',
        'employee_code': 'EMP-1089',
        'full_name': 'Meera Nair',
        'email': 'meera.nair@acme-enterprise.demo',
        'plain_password': 'Employee@2026',
        'department': 'Product Design',
        'title': 'Senior UX Designer',
        'location': 'Mumbai, IN',
        'joined_date': date(2023, 7, 19),
        'role': UserRole.EMPLOYEE,
        'balance': {'annual_used': 1, 'sick_used': 0, 'casual_used': 1},
    },
    {
        'id': 'emp-1114',
        'employee_code': 'EMP-1114',
        'full_name': 'Rohan Verma',
        'email': 'rohan.verma@acme-enterprise.demo',
        'plain_password': 'Employee@2026',
        'department': 'Engineering',
        'title': 'Platform Engineer',
        'location': 'Hyderabad, IN',
        'joined_date': date(2022, 11, 4),
        'role': UserRole.EMPLOYEE,
        'balance': {'annual_used': 0, 'sick_used': 0, 'casual_used': 0},
    },
    {
        'id': 'hr-0208',
        'employee_code': 'HR-0208',
        'full_name': 'Priya Sharma',
        'email': 'priya.sharma@acme-enterprise.demo',
        'plain_password': 'HrAdmin@2026',
        'department': 'Human Resources',
        'title': 'HR Executive',
        'location': 'Bengaluru, IN',
        'joined_date': date(2022, 5, 9),
        'role': UserRole.HR,
        'balance': {'annual_used': 1, 'sick_used': 0, 'casual_used': 0},
    },
    {
        'id': 'hr-0215',
        'employee_code': 'HR-0215',
        'full_name': 'Vikram Rao',
        'email': 'vikram.rao@acme-enterprise.demo',
        'plain_password': 'HrAdmin@2026',
        'department': 'Human Resources',
        'title': 'HR Operations Lead',
        'location': 'Bengaluru, IN',
        'joined_date': date(2021, 8, 2),
        'role': UserRole.HR,
        'balance': {'annual_used': 0, 'sick_used': 0, 'casual_used': 0},
    },
]


def seed_initial_data(db: Session) -> dict[str, int]:
    """
    Idempotently seed predefined employee/HR accounts, 16-day leave balances,
    and initial sample leave requests/tickets without overwriting existing data.
    """
    settings = get_settings()
    summary = {
        'employees_inserted': 0,
        'balances_inserted': 0,
        'leave_requests_inserted': 0,
        'tickets_inserted': 0,
    }

    # 1. Seed predefined employees & HR personnel if missing
    for account in SEED_ACCOUNTS:
        existing_emp = db.scalar(
            select(Employee).where(Employee.email == account['email'])
        )
        if existing_emp is None:
            employee = Employee(
                id=account['id'],
                employee_code=account['employee_code'],
                full_name=account['full_name'],
                email=account['email'],
                password_hash=hash_password(account['plain_password']),
                department=account['department'],
                title=account['title'],
                location=account['location'],
                joined_date=account['joined_date'],
                role=account['role'],
                account_status=AccountStatus.ACTIVE,
            )
            db.add(employee)
            db.flush()
            summary['employees_inserted'] += 1
            target_emp_id = employee.id
        else:
            target_emp_id = existing_emp.id

        # Ensure every seeded employee has a leave balance row (default 8+5+3 = 16 days)
        existing_balance = db.scalar(
            select(LeaveBalance).where(LeaveBalance.employee_id == target_emp_id)
        )
        if existing_balance is None:
            usage = account['balance']
            balance = LeaveBalance(
                id=str(uuid.uuid4()),
                employee_id=target_emp_id,
                annual_total=settings.default_annual_leave_days,
                annual_used=usage['annual_used'],
                sick_total=settings.default_sick_leave_days,
                sick_used=usage['sick_used'],
                casual_total=settings.default_casual_leave_days,
                casual_used=usage['casual_used'],
            )
            db.add(balance)
            summary['balances_inserted'] += 1

    db.flush()

    # 2. Seed sample leave requests ONLY if table is empty (preserve user changes across restarts)
    has_any_leave = db.scalar(select(LeaveRequest.id).limit(1))
    if has_any_leave is None:
        sample_leaves = [
            LeaveRequest(
                id='LR-2026-041',
                employee_id='emp-1042',
                leave_type=LeaveType.ANNUAL,
                start_date=date(2026, 12, 28),
                end_date=date(2026, 12, 30),
                days=3,
                reason='Year-end family travel',
                status=LeaveStatus.PENDING,
                submitted_at=datetime(2026, 12, 15, 9, 30, tzinfo=timezone.utc),
            ),
            LeaveRequest(
                id='LR-2026-034',
                employee_id='emp-1042',
                leave_type=LeaveType.SICK,
                start_date=date(2026, 11, 12),
                end_date=date(2026, 11, 12),
                days=1,
                reason='Seasonal flu and medical rest',
                status=LeaveStatus.APPROVED,
                hr_decision_notes='Approved under standard sick leave policy.',
                approving_hr_id='hr-0208',
                reviewed_at=datetime(2026, 11, 12, 10, 20, tzinfo=timezone.utc),
                submitted_at=datetime(2026, 11, 12, 7, 45, tzinfo=timezone.utc),
            ),
            LeaveRequest(
                id='LR-2026-042',
                employee_id='emp-1089',
                leave_type=LeaveType.ANNUAL,
                start_date=date(2026, 12, 22),
                end_date=date(2026, 12, 24),
                days=3,
                reason='Planned winter vacation',
                status=LeaveStatus.PENDING,
                submitted_at=datetime(2026, 12, 15, 14, 12, tzinfo=timezone.utc),
            ),
            LeaveRequest(
                id='LR-2026-043',
                employee_id='emp-1114',
                leave_type=LeaveType.CASUAL,
                start_date=date(2026, 12, 21),
                end_date=date(2026, 12, 21),
                days=1,
                reason='Personal banking and passport renewal appointment',
                status=LeaveStatus.PENDING,
                submitted_at=datetime(2026, 12, 16, 11, 5, tzinfo=timezone.utc),
            ),
        ]
        db.add_all(sample_leaves)
        summary['leave_requests_inserted'] = len(sample_leaves)

    # 3. Seed sample HR tickets & comments ONLY if table is empty
    has_any_ticket = db.scalar(select(HRTicket.id).limit(1))
    if has_any_ticket is None:
        tkt_1 = HRTicket(
            id='TKT-2026-108',
            employee_id='emp-1042',
            subject='Health insurance dependent addition confirmation',
            description='Submitted dependent enrollment details on Dec 10; requesting confirmation that the updated policy card is active.',
            category=TicketCategory.PAYROLL_BENEFITS,
            priority=TicketPriority.MEDIUM,
            status=TicketStatus.IN_PROGRESS,
            resolution_comments='Verified submission with benefits broker; awaiting final insurer PDF card.',
            assigned_hr_id='hr-0208',
            created_at=datetime(2026, 12, 12, 10, 15, tzinfo=timezone.utc),
            updated_at=datetime(2026, 12, 14, 16, 0, tzinfo=timezone.utc),
        )
        tkt_2 = HRTicket(
            id='TKT-2026-094',
            employee_id='emp-1042',
            subject='Employment verification letter for housing lease',
            description='Need an official signed employment and compensation verification letter.',
            category=TicketCategory.WORKPLACE_OPERATIONS,
            priority=TicketPriority.LOW,
            status=TicketStatus.RESOLVED,
            resolution_comments='Signed verification letter issued and shared via corporate email.',
            assigned_hr_id='hr-0208',
            created_at=datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc),
            updated_at=datetime(2026, 11, 25, 15, 30, tzinfo=timezone.utc),
        )
        tkt_3 = HRTicket(
            id='TKT-2026-112',
            employee_id='emp-1089',
            subject='Public holiday swap adjustment for Nov regional holiday',
            description='Worked on the Nov 1 regional holiday and need the compensatory day credited to casual leave balance.',
            category=TicketCategory.LEAVE_ATTENDANCE,
            priority=TicketPriority.MEDIUM,
            status=TicketStatus.OPEN,
            created_at=datetime(2026, 12, 16, 8, 50, tzinfo=timezone.utc),
            updated_at=datetime(2026, 12, 16, 8, 50, tzinfo=timezone.utc),
        )
        db.add_all([tkt_1, tkt_2, tkt_3])
        db.flush()

        comments = [
            TicketComment(
                id=str(uuid.uuid4()),
                ticket_id=tkt_1.id,
                author_id='hr-0208',
                comment='Verified submission with benefits broker; awaiting final insurer PDF card.',
                is_resolution=False,
                created_at=datetime(2026, 12, 14, 16, 0, tzinfo=timezone.utc),
            ),
            TicketComment(
                id=str(uuid.uuid4()),
                ticket_id=tkt_2.id,
                author_id='hr-0208',
                comment='Signed verification letter issued and shared via corporate email.',
                is_resolution=True,
                created_at=datetime(2026, 11, 25, 15, 30, tzinfo=timezone.utc),
            ),
        ]
        db.add_all(comments)
        summary['tickets_inserted'] = 3

    db.commit()
    return summary
