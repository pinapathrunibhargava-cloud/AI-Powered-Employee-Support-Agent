"""Playwright UI tests for Login, RBAC route guards, and session logout."""

from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from pages.employee_dashboard_page import EmployeeDashboardPage
from pages.hr_dashboard_page import HRDashboardPage
from pages.login_page import LoginPage


def test_login_form_validation_password_toggle_and_invalid_credentials(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.open()

    expect(login_page.email_input).to_be_visible()
    expect(login_page.password_input).to_have_attribute('type', 'password')
    login_page.toggle_password_button.click()
    expect(login_page.password_input).to_have_attribute('type', 'text')
    login_page.toggle_password_button.click()
    expect(login_page.password_input).to_have_attribute('type', 'password')

    # Empty required field validation
    login_page.sign_in_button.click()
    expect(page.get_by_text('Corporate email address is required.')).to_be_visible()
    expect(page.get_by_text('Password is required.')).to_be_visible()

    # Invalid login credentials against real backend
    login_page.login('arun.kumar@acme-enterprise.demo', 'WrongPass@999')
    expect(page.get_by_text('Sign-in unsuccessful')).to_be_visible()
    expect(page).to_have_url(re.compile(r'/login$'))


def test_protected_routes_require_authentication(page: Page) -> None:
    page.goto('/employee')
    expect(page).to_have_url(re.compile(r'/login$'))

    page.goto('/hr')
    expect(page).to_have_url(re.compile(r'/login$'))


def test_employee_login_role_navigation_isolation_and_logout(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('arun.kumar@acme-enterprise.demo', 'Employee@2026', remember=True)

    employee_page = EmployeeDashboardPage(page)
    employee_page.wait_until_loaded()
    expect(page).to_have_url(re.compile(r'/employee$'))
    expect(page.get_by_role('banner').get_by_text('Arun Kumar')).to_be_visible()

    # Employee cannot access HR dashboard directly -> Access Restricted screen + Return button
    page.goto('/hr')
    expect(page.get_by_role('heading', name='Access Restricted')).to_be_visible()
    page.get_by_role('button', name='Return to Employee Workspace').click()
    employee_page.wait_until_loaded()
    expect(page).to_have_url(re.compile(r'/employee$'))

    # Logout clears session and blocks subsequent protected route navigation
    employee_page.logout()
    login_page.heading.wait_for(state='visible')
    page.goto('/employee')
    expect(page).to_have_url(re.compile(r'/login$'))


def test_hr_login_role_navigation_isolation_and_logout(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    hr_page = HRDashboardPage(page)
    hr_page.wait_until_loaded()
    expect(page).to_have_url(re.compile(r'/hr$'))
    expect(page.get_by_role('banner').get_by_text('Priya Sharma')).to_be_visible()

    # HR user cannot access employee-only dashboard -> Access Restricted screen + Return button
    page.goto('/employee')
    expect(page.get_by_role('heading', name='Access Restricted')).to_be_visible()
    page.get_by_role('button', name='Return to HR Dashboard').click()
    hr_page.wait_until_loaded()
    expect(page).to_have_url(re.compile(r'/hr$'))

    hr_page.logout()
    login_page.heading.wait_for(state='visible')
