"""Playwright UI tests for the Employee Dashboard, balances, records, and error states."""

from __future__ import annotations

from playwright.sync_api import Page, Route, expect

from pages.employee_dashboard_page import EmployeeDashboardPage
from pages.login_page import LoginPage


def test_employee_dashboard_identity_balances_history_and_navigation(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('arun.kumar@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(page)
    emp_page.wait_until_loaded()

    # Identity and quick-access rail balances from isolated seeded SQLite DB
    expect(page.get_by_role('banner').get_by_text('Arun Kumar')).to_be_visible()
    expect(page.get_by_text('Software Engineer · Engineering')).to_be_visible()
    expect(emp_page.quick_rail).to_be_visible()
    expect(emp_page.quick_rail.get_by_text('Total Remaining')).to_be_visible()
    expect(emp_page.quick_rail.get_by_text('13 / 16d')).to_be_visible()

    # Navigate to Leave & Balances
    emp_page.open_leave_section()
    expect(page.get_by_text('Total Entitlement')).to_be_visible()
    expect(page.get_by_text('Annual Leave').first).to_be_visible()
    expect(page.get_by_text('Sick Leave').first).to_be_visible()
    expect(page.get_by_text('Casual Leave').first).to_be_visible()
    expect(page.get_by_text('LR-2026-041')).to_be_visible()
    expect(page.get_by_text('LR-2026-034')).to_be_visible()

    # Navigate to HR Support Tickets and inspect comment thread
    emp_page.open_tickets_section()
    expect(page.get_by_text('TKT-2026-108')).to_be_visible()
    expect(page.get_by_text('TKT-2026-094')).to_be_visible()
    page.get_by_role('button', name='View Comments').first.click()
    expect(page.get_by_text('Verified submission with benefits broker')).to_be_visible()

    # Navigate back to AI Assistant
    emp_page.nav_assistant.click()
    emp_page.wait_until_loaded()


def test_employee_dashboard_handles_leave_api_error_gracefully(page: Page) -> None:
    def _fail_leave_balance(route: Route) -> None:
        route.fulfill(
            status=503,
            content_type='application/json',
            body='{"detail": "Simulated temporary leave service failure"}',
        )

    page.route('**/api/v1/employee/leave-balance', _fail_leave_balance)

    login_page = LoginPage(page)
    login_page.open()
    login_page.login('arun.kumar@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(page)
    emp_page.wait_until_loaded()
    expect(emp_page.quick_rail.get_by_text('Simulated temporary leave service failure')).to_be_visible()
    expect(emp_page.quick_rail.get_by_role('button', name='Retry')).to_be_visible()
