"""Actual deployed-application Playwright E2E tests against http://localhost:5174.

Zero API mocking (no page.route). Requires LIVE_APP_TESTS=1.
Tests Employee & HR real workflows, Stage B conversation persistence across reload,
Source References default-collapsed toggle, composer behavior, and deletes test conversations.
"""

from __future__ import annotations

from collections.abc import Generator
import json
import os
from pathlib import Path
import re
import urllib.request

from playwright.sync_api import Browser, BrowserContext, ConsoleMessage, Page, Response, expect, sync_playwright
import pytest

LIVE_ENABLED = os.getenv('LIVE_APP_TESTS') == '1'
FRONTEND_URL = os.getenv('LIVE_FRONTEND_URL', 'http://localhost:5174').rstrip('/')
BACKEND_URL = os.getenv('LIVE_BACKEND_URL', 'http://localhost:8002').rstrip('/')

pytestmark = pytest.mark.skipif(
    not LIVE_ENABLED,
    reason='Actual deployed-application Playwright suite requires LIVE_APP_TESTS=1.',
)


def _find_chrome_executable() -> str | None:
    local_app_data = Path(os.environ.get('LOCALAPPDATA', ''))
    ms_pw = local_app_data / 'ms-playwright'
    if ms_pw.exists():
        for candidate in sorted(ms_pw.glob('chromium-*/chrome-win64/chrome.exe')):
            return str(candidate)
    return None


@pytest.fixture(scope='module')
def live_browser() -> Generator[Browser, None, None]:
    with sync_playwright() as p:
        exe = _find_chrome_executable()
        launch_kwargs: dict[str, object] = {'headless': True}
        if exe:
            launch_kwargs['executable_path'] = exe
        else:
            launch_kwargs['channel'] = 'chrome'
        browser = p.chromium.launch(**launch_kwargs)
        yield browser
        browser.close()


@pytest.fixture()
def live_page(live_browser: Browser) -> Generator[Page, None, None]:
    context: BrowserContext = live_browser.new_context(viewport={'width': 1366, 'height': 900})
    page = context.new_page()
    console_errors: list[str] = []
    server_errors: list[str] = []

    def _on_console(msg: ConsoleMessage) -> None:
        if msg.type == 'error':
            console_errors.append(msg.text)

    def _on_response(resp: Response) -> None:
        if resp.status >= 500:
            server_errors.append(f'{resp.status} {resp.url}')

    page.on('console', _on_console)
    page.on('response', _on_response)
    yield page
    context.close()
    assert not console_errors, f'Browser console errors detected: {console_errors}'
    assert not server_errors, f'HTTP >=500 responses detected: {server_errors}'


def _login_ui(page: Page, email: str, password: str) -> None:
    page.goto(f'{FRONTEND_URL}/login', wait_until='domcontentloaded')
    page.locator('#login-email').fill(email)
    page.locator('#login-password').fill(password)
    page.get_by_role('button', name='Sign In', exact=True).click()


def _cleanup_conversations_by_prefix(email: str, password: str, prefix: str) -> None:
    login_req = urllib.request.Request(
        f'{BACKEND_URL}/api/v1/auth/login',
        data=json.dumps({'email': email, 'password': password}).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(login_req, timeout=10) as resp:
        token = json.loads(resp.read().decode('utf-8'))['accessToken']
    list_req = urllib.request.Request(
        f'{BACKEND_URL}/api/v1/assistant/conversations',
        headers={'Authorization': f'Bearer {token}'},
        method='GET',
    )
    with urllib.request.urlopen(list_req, timeout=10) as resp:
        convs = json.loads(resp.read().decode('utf-8'))
    for conv in convs:
        if prefix in (conv.get('title') or ''):
            del_req = urllib.request.Request(
                f"{BACKEND_URL}/api/v1/assistant/conversations/{conv['id']}",
                headers={'Authorization': f'Bearer {token}'},
                method='DELETE',
            )
            with urllib.request.urlopen(del_req, timeout=10):
                pass


def test_live_employee_dashboard_composer_and_records(live_page: Page) -> None:
    _login_ui(live_page, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')
    expect(live_page).to_have_url(re.compile(r'/employee'))
    expect(live_page.get_by_role('heading', name='AI Employee Support Assistant')).to_be_visible()

    # Check composer auto-resize & bottom anchor
    composer = live_page.locator('#assistant-message-input')
    expect(composer).to_be_visible()
    initial_height = composer.evaluate('el => el.clientHeight')
    composer.fill('Line 1\nLine 2\nLine 3\nLine 4\nLine 5\nLine 6')
    expanded_height = composer.evaluate('el => el.clientHeight')
    assert expanded_height > initial_height
    composer.fill('')

    # Check Leave & Balances and HR Support Tickets views against real MySQL
    live_page.get_by_role('navigation', name='Workspace navigation').get_by_role(
        'button', name=re.compile(r'Leave & Balances')
    ).click()
    expect(live_page.get_by_text('16 days', exact=False).first).to_be_visible()
    live_page.get_by_role('navigation', name='Workspace navigation').get_by_role(
        'button', name=re.compile(r'HR Support Tickets')
    ).click()
    expect(live_page.get_by_role('heading', name='HR Support Tickets', exact=True)).to_be_visible()


def test_live_assistant_persistence_reload_source_references_and_delete(live_page: Page) -> None:
    question_prefix = 'What is the annual leave entitlement at Acme Enterprise'
    try:
        _login_ui(live_page, 'arun.kumar@acme-enterprise.demo', 'Employee@2026')
        expect(live_page).to_have_url(re.compile(r'/employee'))

        # Start a dedicated new conversation so we never append to an existing pre-session chat
        live_page.get_by_role('button', name='New Conversation', exact=True).click()
        composer = live_page.locator('#assistant-message-input')
        composer.fill(f'{question_prefix}?')
        live_page.get_by_role('button', name='Send message').click()

        # Wait for real ChromaDB + Groq response
        toggle = live_page.get_by_role('button', name=re.compile(r'^Source References')).first
        expect(toggle).to_be_visible(timeout=45000)
        expect(toggle).to_have_attribute('aria-expanded', 'false')

        # Expand Source References and verify citation, then collapse
        toggle.click()
        expect(toggle).to_have_attribute('aria-expanded', 'true')
        expect(live_page.get_by_text('01_HR_and_Employee_Leave_Policy.txt', exact=False).first).to_be_visible()
        toggle.click()
        expect(toggle).to_have_attribute('aria-expanded', 'false')

        # Reload browser and verify persisted conversation restores from MySQL
        live_page.reload()
        expect(live_page.get_by_role('heading', name='AI Employee Support Assistant')).to_be_visible()
        recent_btn = live_page.locator('aside').get_by_role(
            'button', name=re.compile(r'What is the annual leave entitlement', re.IGNORECASE)
        ).first
        expect(recent_btn).to_be_visible(timeout=15000)
        recent_btn.click()

        reloaded_toggle = live_page.get_by_role('button', name=re.compile(r'^Source References')).first
        expect(reloaded_toggle).to_be_visible(timeout=15000)
        expect(reloaded_toggle).to_have_attribute('aria-expanded', 'false')

        # Delete test conversation via UI confirmation modal
        del_btn = live_page.locator('aside').get_by_role(
            'button', name=re.compile(r'^Delete conversation What is the annual leave', re.IGNORECASE)
        ).first
        del_btn.click()
        dialog = live_page.get_by_role('dialog')
        expect(dialog).to_be_visible()
        dialog.get_by_role('button', name='Delete', exact=True).click()
        expect(live_page.get_by_text('Conversation deleted.')).to_be_visible()
        expect(recent_btn).to_have_count(0)
    finally:
        _cleanup_conversations_by_prefix(
            'arun.kumar@acme-enterprise.demo', 'Employee@2026', 'What is the annual leave'
        )


def test_live_hr_dashboard_directory_tickets_and_knowledge_base(live_page: Page) -> None:
    _login_ui(live_page, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')
    expect(live_page).to_have_url(re.compile(r'/hr'))
    expect(live_page.get_by_role('heading', name='HR Operations Overview')).to_be_visible()

    # DEF-UI-001 check on real MySQL employees
    live_page.get_by_role('button', name=re.compile(r'Employee Info')).click()
    expect(live_page.get_by_text('Arun Kumar')).to_be_visible()
    expect(live_page.get_by_text('EMP-1042')).to_be_visible()

    # Preserved ticket check
    live_page.get_by_role('button', name=re.compile(r'Support Tickets')).click()
    expect(live_page.locator('button', has_text='TKT-2026-7D54A9').first).to_be_visible()

    # Knowledge Base 6 indexed UAT documents check
    live_page.get_by_role('button', name=re.compile(r'Knowledge Base')).click()
    expect(live_page.get_by_text('01_HR_and_Employee_Leave_Policy.txt', exact=False).first).to_be_visible()
    expect(live_page.get_by_text('06_Company_Tools_and_Organizational_Information.txt', exact=False).first).to_be_visible()
