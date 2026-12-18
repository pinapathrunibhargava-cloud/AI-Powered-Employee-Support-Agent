"""Playwright E2E tests for HR Leave Request approval, rejection, and filtering."""

from __future__ import annotations

import json
import urllib.request
from typing import Any

from playwright.sync_api import Page, expect

from pages.hr_dashboard_page import HRDashboardPage
from pages.login_page import LoginPage


def _create_isolated_leave_request(
    backend_url: str,
    *,
    start_date: str,
    end_date: str,
    reason: str,
) -> dict[str, Any]:
    login_req = urllib.request.Request(
        f'{backend_url}/api/v1/auth/login',
        data=json.dumps(
            {
                'email': 'meera.nair@acme-enterprise.demo',
                'password': 'Employee@2026',
            }
        ).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(login_req, timeout=10) as resp:
        token = json.loads(resp.read().decode('utf-8'))['accessToken']

    create_req = urllib.request.Request(
        f'{backend_url}/api/v1/employee/leave-requests',
        data=json.dumps(
            {
                'leaveType': 'Casual Leave',
                'startDate': start_date,
                'endDate': end_date,
                'reason': reason,
            }
        ).encode('utf-8'),
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {token}',
        },
        method='POST',
    )
    with urllib.request.urlopen(create_req, timeout=10) as resp:
        return json.loads(resp.read().decode('utf-8'))


def test_hr_leave_approval_rejection_remarks_and_filtering(
    page: Page,
    isolated_app: dict[str, Any],
) -> None:
    approve_reason = 'QA UI Stage5 Approve Isolated Request'
    reject_reason = 'QA UI Stage5 Reject Isolated Request'

    req_to_approve = _create_isolated_leave_request(
        isolated_app['backend_url'],
        start_date='2027-11-03',
        end_date='2027-11-03',
        reason=approve_reason,
    )
    req_to_reject = _create_isolated_leave_request(
        isolated_app['backend_url'],
        start_date='2027-11-09',
        end_date='2027-11-09',
        reason=reject_reason,
    )

    login_page = LoginPage(page)
    login_page.open()
    login_page.login('priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    hr_page = HRDashboardPage(page)
    hr_page.wait_until_loaded()
    hr_page.open_leave_tab()

    # 1. Approve isolated request
    hr_page.leave_search_input.fill(req_to_approve['id'])
    row_approve = page.locator('tbody tr', has_text=req_to_approve['id'])
    expect(row_approve).to_be_visible()
    row_approve.get_by_role('button', name='Approve').click()

    hr_page.leave_decision_note_input.fill('Approved via Playwright QA check.')
    hr_page.confirm_approval_button.click()
    expect(page.get_by_text('Leave decision recorded')).to_be_visible()
    expect(row_approve.get_by_text('Approved', exact=True)).to_be_visible()

    # 2. Verify required rejection remarks validation, then reject second isolated request
    hr_page.leave_search_input.fill(req_to_reject['id'])
    row_reject = page.locator('tbody tr', has_text=req_to_reject['id'])
    expect(row_reject).to_be_visible()
    row_reject.get_by_role('button', name='Reject').click()

    hr_page.confirm_rejection_button.click()
    expect(
        page.get_by_text('Please enter rejection remarks so the employee understands the decision.')
    ).to_be_visible()

    hr_page.leave_decision_note_input.fill('Team sprint freeze window; please reschedule.')
    hr_page.confirm_rejection_button.click()
    expect(page.get_by_text('Leave decision recorded')).to_be_visible()
    expect(row_reject.get_by_text('Rejected', exact=True)).to_be_visible()

    # 3. Verify status filters
    hr_page.leave_search_input.fill('')
    page.get_by_role('button', name='Rejected', exact=True).click()
    expect(page.locator('tbody tr', has_text=req_to_reject['id'])).to_be_visible()
    page.get_by_role('button', name='Approved', exact=True).click()
    expect(page.locator('tbody tr', has_text=req_to_approve['id'])).to_be_visible()
