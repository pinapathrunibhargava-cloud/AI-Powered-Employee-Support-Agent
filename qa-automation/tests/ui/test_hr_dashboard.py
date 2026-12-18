"""Playwright UI tests for HR Dashboard KPIs, tab navigation, and directory panel."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from pages.hr_dashboard_page import HRDashboardPage
from pages.login_page import LoginPage


def test_hr_dashboard_overview_kpis_tabs_and_employee_directory(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    hr_page = HRDashboardPage(page)
    hr_page.wait_until_loaded()
    expect(page.get_by_role('banner').get_by_text('Priya Sharma')).to_be_visible()

    # Verify KPI summary cards on Overview
    for metric_label in (
        'Total Leave Requests',
        'Pending Requests',
        'Approved Requests',
        'Rejected Requests',
        'Total HR Tickets',
        'Open Tickets',
        'In-Progress Tickets',
        'Resolved Tickets',
    ):
        expect(page.get_by_text(metric_label)).to_be_visible()

    # Compact Pending Leave Requests and HR Ticket Queue on Overview
    expect(page.get_by_text('Pending Leave Requests')).to_be_visible()
    expect(page.get_by_text('HR Support Ticket Queue')).to_be_visible()

    # Navigate across Leave Requests and Support Tickets tabs
    hr_page.open_leave_tab()
    expect(page.get_by_text('Employee Leave Requests')).to_be_visible()

    hr_page.open_tickets_tab()
    expect(page.get_by_text('Ticket Details & Resolution')).to_be_visible()

    # Navigate to Employee Info tab and verify actual seeded employees load from GET /api/v1/hr/employees (DEF-UI-001 fix)
    hr_page.open_employees_tab()
    expect(page.get_by_text('Arun Kumar')).to_be_visible()
    expect(page.get_by_text('Meera Nair')).to_be_visible()
    expect(page.get_by_text('Rohan Verma')).to_be_visible()
    expect(page.get_by_text('EMP-1042', exact=False)).to_be_visible()

    directory_search = page.get_by_label('Search employee directory')
    directory_search.fill('Meera')
    expect(page.get_by_text('Meera Nair')).to_be_visible()
    expect(page.get_by_text('Arun Kumar')).to_have_count(0)
    directory_search.fill('')

    # Navigate to Knowledge Base and back to Overview
    hr_page.open_knowledge_base_tab()
    hr_page.nav_overview.click()
    hr_page.wait_until_loaded()
