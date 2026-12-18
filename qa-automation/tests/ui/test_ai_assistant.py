"""Playwright browser tests for the Employee AI Assistant workspace."""

from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from pages.assistant_page import AssistantPage
from pages.employee_dashboard_page import EmployeeDashboardPage
from pages.login_page import LoginPage


def test_ai_assistant_rag_citations_tool_response_history_and_errors(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('arun.kumar@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(page)
    emp_page.wait_until_loaded()

    assistant = AssistantPage(page)
    expect(assistant.workspace_section).to_be_visible()
    expect(page.get_by_role('heading', name='Welcome back, Arun')).to_be_visible()

    # Empty or whitespace message keeps Send button disabled
    expect(assistant.send_button).to_be_disabled()
    assistant.message_input.fill('   ')
    expect(assistant.send_button).to_be_disabled()

    # 1. Submit grounded RAG policy question and verify citations
    assistant.send_message('What is the annual leave entitlement policy?')
    expect(page.get_by_text('What is the annual leave entitlement policy?').first).to_be_visible()
    expect(
        page.get_by_text('16 days of annual leave entitlement per year', exact=False)
    ).to_be_visible()
    expect(assistant.loading_banner).to_be_hidden()
    expect(assistant.source_references_toggle).to_be_visible()
    expect(assistant.source_references_toggle).to_have_attribute('aria-expanded', 'false')
    expect(page.get_by_text('01_Employee_Leave_Policy.md', exact=False)).to_be_hidden()

    # Expand Source References on click, then collapse again
    assistant.source_references_toggle.click()
    expect(assistant.source_references_toggle).to_have_attribute('aria-expanded', 'true')
    expect(page.get_by_text('01_Employee_Leave_Policy.md', exact=False)).to_be_visible()
    assistant.source_references_toggle.click()
    expect(assistant.source_references_toggle).to_have_attribute('aria-expanded', 'false')
    expect(page.get_by_text('01_Employee_Leave_Policy.md', exact=False)).to_be_hidden()

    # 2. Submit read-only agent tool question for leave balance
    assistant.send_message('Check my remaining leave balance please')
    expect(page.get_by_text('check_leave_balance')).to_be_visible()
    expect(page.get_by_text('Total remaining: 13 of 16 days', exact=False)).to_be_visible()

    # 3. Simulate backend/upstream Groq error safely
    assistant.send_message('__SIMULATE_BACKEND_ERROR__')
    expect(page.get_by_text('Unable to process request')).to_be_visible()
    expect(
        page.get_by_text('Simulated assistant backend error for UI error-handling verification.')
    ).to_be_visible()
    expect(page.get_by_role('button', name='Retry Last Question')).to_be_visible()

    # 4. Start new conversation resets workspace while preserving history in Recent Chats
    assistant.new_conversation_button.click()
    expect(page.get_by_role('heading', name='Welcome back, Arun')).to_be_visible()
    expect(
        page.locator('aside').get_by_role(
            'button', name=re.compile(r'^What is the annual leave entitlement polic')
        )
    ).to_be_visible()


def test_ai_assistant_conversation_persistence_reload_and_delete(page: Page) -> None:
    """Verify Stage B conversation persistence across reload, switching, and delete confirmation."""
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('meera.nair@acme-enterprise.demo', 'Employee@2026')

    emp_page = EmployeeDashboardPage(page)
    emp_page.wait_until_loaded()
    assistant = AssistantPage(page)

    prompt = 'What is the annual leave entitlement policy?'
    assistant.send_message(prompt)
    expect(assistant.source_references_toggle).to_be_visible()

    # Reload the page and verify conversation persists in Recent Chats
    page.reload()
    emp_page.wait_until_loaded()
    chat_btn = page.locator('aside').get_by_role(
        'button', name=re.compile(r'^What is the annual leave entitlement polic')
    ).first
    expect(chat_btn).to_be_visible()
    chat_btn.click()
    expect(
        page.get_by_text('16 days of annual leave entitlement per year', exact=False)
    ).to_be_visible()
    expect(assistant.source_references_toggle).to_have_attribute('aria-expanded', 'false')

    # Delete conversation via confirmation modal
    delete_btn = page.locator('aside').get_by_role(
        'button', name=re.compile(r'^Delete conversation ')
    ).first
    delete_btn.click()
    dialog = page.get_by_role('dialog')
    expect(dialog).to_be_visible()
    dialog.get_by_role('button', name='Delete', exact=True).click()
    expect(page.get_by_text('Conversation deleted.')).to_be_visible()
    expect(chat_btn).to_have_count(0)
