"""Playwright E2E tests for Employee Ticket submission and HR Ticket management."""

from __future__ import annotations

import uuid

from playwright.sync_api import Page, expect

from pages.employee_dashboard_page import EmployeeDashboardPage
from pages.hr_dashboard_page import HRDashboardPage
from pages.login_page import LoginPage


def test_employee_creates_ticket_and_hr_updates_status_with_comment(page: Page) -> None:
    unique_subject = f'QA Stage5 Tax Receipt {uuid.uuid4().hex[:6]}'
    unique_comment = 'Verified updated Form-16 document uploaded to payroll portal.'

    # 1. Employee submits a new HR ticket in the UI
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('rohan.verma@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(page)
    emp_page.wait_until_loaded()
    emp_page.open_tickets_section()

    emp_page.ticket_category_select.select_option('Payroll & Benefits')
    emp_page.ticket_priority_select.select_option('High')
    emp_page.ticket_subject_input.fill(unique_subject)
    emp_page.ticket_description_input.fill(
        'Requesting updated quarterly tax withholding acknowledgment from HR payroll.'
    )
    emp_page.submit_ticket_button.click()

    expect(page.get_by_text('Ticket created')).to_be_visible()
    expect(page.get_by_text(unique_subject)).to_be_visible()
    emp_page.logout()

    # 2. HR searches, filters, inspects, and resolves the new isolated ticket
    login_page.heading.wait_for(state='visible')
    login_page.login('priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    hr_page = HRDashboardPage(page)
    hr_page.wait_until_loaded()
    hr_page.open_tickets_tab()

    hr_page.ticket_search_input.fill(unique_subject)
    ticket_button = page.locator('button', has_text=unique_subject).first
    expect(ticket_button).to_be_visible()
    ticket_button.click()

    expect(page.get_by_role('heading', name=unique_subject)).to_be_visible()
    hr_page.ticket_status_select.select_option('Resolved')
    hr_page.ticket_comment_input.fill(unique_comment)
    hr_page.save_ticket_button.click()

    expect(page.get_by_text('Ticket updated')).to_be_visible()
    expect(page.get_by_text(unique_comment).first).to_be_visible()

    # Verify Resolved filter lists the updated ticket
    page.get_by_role('button', name='Resolved', exact=True).click()
    expect(page.locator('button', has_text=unique_subject).first).to_be_visible()
