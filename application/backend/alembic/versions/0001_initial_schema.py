"""Initial database schema for employees, leave balances, leave requests, HR tickets, and ticket comments.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-17
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'employees',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('employee_code', sa.String(length=32), nullable=False),
        sa.Column('full_name', sa.String(length=120), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('title', sa.String(length=100), nullable=False),
        sa.Column('location', sa.String(length=100), nullable=False),
        sa.Column('joined_date', sa.Date(), nullable=False),
        sa.Column(
            'role',
            sa.Enum('employee', 'hr', name='user_role_enum'),
            nullable=False,
        ),
        sa.Column(
            'account_status',
            sa.Enum('active', 'inactive', name='account_status_enum'),
            nullable=False,
        ),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_employees_email'), 'employees', ['email'], unique=True)
    op.create_index(
        op.f('ix_employees_employee_code'),
        'employees',
        ['employee_code'],
        unique=True,
    )

    op.create_table(
        'leave_balances',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('employee_id', sa.String(length=36), nullable=False),
        sa.Column('annual_total', sa.Integer(), nullable=False),
        sa.Column('annual_used', sa.Integer(), nullable=False),
        sa.Column('sick_total', sa.Integer(), nullable=False),
        sa.Column('sick_used', sa.Integer(), nullable=False),
        sa.Column('casual_total', sa.Integer(), nullable=False),
        sa.Column('casual_used', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('annual_total >= 0', name='ck_annual_total_non_neg'),
        sa.CheckConstraint('annual_used >= 0', name='ck_annual_used_non_neg'),
        sa.CheckConstraint('annual_used <= annual_total', name='ck_annual_used_lte_total'),
        sa.CheckConstraint('sick_total >= 0', name='ck_sick_total_non_neg'),
        sa.CheckConstraint('sick_used >= 0', name='ck_sick_used_non_neg'),
        sa.CheckConstraint('sick_used <= sick_total', name='ck_sick_used_lte_total'),
        sa.CheckConstraint('casual_total >= 0', name='ck_casual_total_non_neg'),
        sa.CheckConstraint('casual_used >= 0', name='ck_casual_used_non_neg'),
        sa.CheckConstraint('casual_used <= casual_total', name='ck_casual_used_lte_total'),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_leave_balances_employee_id'),
        'leave_balances',
        ['employee_id'],
        unique=True,
    )

    op.create_table(
        'leave_requests',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('employee_id', sa.String(length=36), nullable=False),
        sa.Column(
            'leave_type',
            sa.Enum('Annual Leave', 'Sick Leave', 'Casual Leave', name='leave_type_enum'),
            nullable=False,
        ),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('days', sa.Integer(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column(
            'status',
            sa.Enum('Pending', 'Approved', 'Rejected', name='leave_status_enum'),
            nullable=False,
        ),
        sa.Column('hr_decision_notes', sa.Text(), nullable=True),
        sa.Column('approving_hr_id', sa.String(length=36), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('end_date >= start_date', name='ck_leave_end_gte_start'),
        sa.CheckConstraint('days >= 1', name='ck_leave_days_positive'),
        sa.ForeignKeyConstraint(
            ['approving_hr_id'], ['employees.id'], ondelete='SET NULL'
        ),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_leave_requests_approving_hr_id'),
        'leave_requests',
        ['approving_hr_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_leave_requests_employee_id'),
        'leave_requests',
        ['employee_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_leave_requests_status'), 'leave_requests', ['status'], unique=False
    )

    op.create_table(
        'hr_tickets',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('employee_id', sa.String(length=36), nullable=False),
        sa.Column('subject', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column(
            'category',
            sa.Enum(
                'Payroll & Benefits',
                'Leave & Attendance',
                'Policy Clarification',
                'Onboarding & Access',
                'Workplace & HR Operations',
                name='ticket_category_enum',
            ),
            nullable=False,
        ),
        sa.Column(
            'priority',
            sa.Enum('Low', 'Medium', 'High', name='ticket_priority_enum'),
            nullable=False,
        ),
        sa.Column(
            'status',
            sa.Enum(
                'Open',
                'In Progress',
                'Resolved',
                'Closed',
                name='ticket_status_enum',
            ),
            nullable=False,
        ),
        sa.Column('resolution_comments', sa.Text(), nullable=True),
        sa.Column('assigned_hr_id', sa.String(length=36), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ['assigned_hr_id'], ['employees.id'], ondelete='SET NULL'
        ),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_hr_tickets_assigned_hr_id'),
        'hr_tickets',
        ['assigned_hr_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_hr_tickets_employee_id'),
        'hr_tickets',
        ['employee_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_hr_tickets_status'), 'hr_tickets', ['status'], unique=False
    )

    op.create_table(
        'ticket_comments',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('ticket_id', sa.String(length=36), nullable=False),
        sa.Column('author_id', sa.String(length=36), nullable=False),
        sa.Column('comment', sa.Text(), nullable=False),
        sa.Column('is_resolution', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['author_id'], ['employees.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['ticket_id'], ['hr_tickets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_ticket_comments_author_id'),
        'ticket_comments',
        ['author_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_ticket_comments_ticket_id'),
        'ticket_comments',
        ['ticket_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_ticket_comments_ticket_id'), table_name='ticket_comments')
    op.drop_index(op.f('ix_ticket_comments_author_id'), table_name='ticket_comments')
    op.drop_table('ticket_comments')

    op.drop_index(op.f('ix_hr_tickets_status'), table_name='hr_tickets')
    op.drop_index(op.f('ix_hr_tickets_employee_id'), table_name='hr_tickets')
    op.drop_index(op.f('ix_hr_tickets_assigned_hr_id'), table_name='hr_tickets')
    op.drop_table('hr_tickets')

    op.drop_index(op.f('ix_leave_requests_status'), table_name='leave_requests')
    op.drop_index(op.f('ix_leave_requests_employee_id'), table_name='leave_requests')
    op.drop_index(
        op.f('ix_leave_requests_approving_hr_id'), table_name='leave_requests'
    )
    op.drop_table('leave_requests')

    op.drop_index(op.f('ix_leave_balances_employee_id'), table_name='leave_balances')
    op.drop_table('leave_balances')

    op.drop_index(op.f('ix_employees_employee_code'), table_name='employees')
    op.drop_index(op.f('ix_employees_email'), table_name='employees')
    op.drop_table('employees')
