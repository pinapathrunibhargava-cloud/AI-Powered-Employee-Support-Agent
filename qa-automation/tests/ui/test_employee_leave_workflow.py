"""Playwright E2E tests for Employee Leave validation, submission, and Agent confirmation."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from pages.assistant_page import AssistantPage
from pages.employee_dashboard_page import EmployeeDashboardPage
from pages.login_page import LoginPage


def test_employee_leave_form_validation_and_submission(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('rohan.verma@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(page)
    emp_page.wait_until_loaded()
    emp_page.open_leave_section()

    # Missing required fields validation
    emp_page.submit_leave_button.click()
    expect(page.get_by_text('Start date is required.')).to_be_visible()
    expect(page.get_by_text('End date is required.')).to_be_visible()
    expect(page.get_by_text('Reason for leave is required.')).to_be_visible()

    # Invalid reversed date range
    emp_page.submit_leave_form(
        leave_type='Casual Leave',
        start_date='2027-09-10',
        end_date='2027-09-05',
        reason='Invalid reversed dates check',
    )
    expect(page.get_by_text('End date cannot be earlier than start date.')).to_be_visible()

    # Valid submission refreshes request history in real isolated backend
    unique_reason = 'QA UI Stage5 family dental checkup'
    emp_page.submit_leave_form(
        leave_type='Casual Leave',
        start_date='2027-09-14',
        end_date='2027-09-14',
        reason=unique_reason,
    )
    expect(page.get_by_text('Leave request submitted')).to_be_visible()
    expect(page.get_by_text(unique_reason)).to_be_visible()


def test_ai_agent_leave_missing_details_cancel_and_confirm_workflow(utc_page: Page) -> None:
    """Runs confirmation workflow in UTC browser context to verify full cancel/confirm UI."""
    login_page = LoginPage(utc_page)
    login_page.open()
    login_page.login('rohan.verma@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(utc_page)
    emp_page.wait_until_loaded()
    assistant = AssistantPage(utc_page)

    # 1. Missing leave details triggers clarification (no draft card)
    assistant.send_message('I want to apply for leave')
    expect(
        utc_page.get_by_text('please include the leave type, start and end dates', exact=False)
    ).to_be_visible()
    expect(assistant.confirm_submit_button).to_have_count(0)

    # 2. Complete leave details stage PendingAgentAction card -> Cancel
    assistant.send_message('Submit Casual Leave on 2027-10-12')
    expect(utc_page.get_by_text('Awaiting Confirmation')).to_be_visible()
    expect(assistant.confirm_submit_button).to_be_visible()
    expect(assistant.cancel_draft_button).to_be_visible()

    assistant.cancel_draft_button.click()
    expect(utc_page.get_by_text('Cancelled', exact=True).first).to_be_visible()
    expect(assistant.confirm_submit_button).to_have_count(0)

    # 3. Stage again in fresh conversation -> Confirm & Submit -> single record created
    assistant.new_conversation_button.click()
    assistant.send_message('Submit Casual Leave on 2027-10-12')
    expect(assistant.confirm_submit_button).to_be_visible()
    assistant.confirm_submit_button.click()

    expect(utc_page.get_by_text('Reference ID: LR-')).to_be_visible()
    # Buttons disappear after confirmation, preventing duplicate re-submission
    expect(assistant.confirm_submit_button).to_have_count(0)

    # Verify leave history refreshed with newly confirmed record
    emp_page.open_leave_section()
    expect(
        utc_page.get_by_text('Scheduled personal appointment requested via AI Assistant')
    ).to_be_visible()


def test_confirmation_card_timezone_mismatch_defect_in_ist(ist_page: Page) -> None:
    """DEF-UI-002 regression: Asia/Kolkata (+05:30) browser must keep active 15m draft confirmable."""
    login_page = LoginPage(ist_page)
    login_page.open()
    login_page.login('rohan.verma@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(ist_page)
    emp_page.wait_until_loaded()
    assistant = AssistantPage(ist_page)

    assistant.send_message('Submit Casual Leave on 2027-10-15')
    expect(ist_page.get_by_text('Awaiting Confirmation')).to_be_visible()
    expect(ist_page.get_by_text('Expired', exact=True)).to_have_count(0)
    expect(assistant.confirm_submit_button).to_be_visible()
    expect(assistant.cancel_draft_button).to_be_visible()

    assistant.confirm_submit_button.click()
    ref_locator = ist_page.get_by_text('Reference ID: LR-')
    expect(ref_locator).to_be_visible()
    created_id = (ref_locator.text_content() or '').replace('Reference ID:', '').strip()
    assert created_id.startswith('LR-')
    expect(assistant.confirm_submit_button).to_have_count(0)

    emp_page.open_leave_section()
    expect(ist_page.get_by_text(created_id, exact=True)).to_be_visible()
