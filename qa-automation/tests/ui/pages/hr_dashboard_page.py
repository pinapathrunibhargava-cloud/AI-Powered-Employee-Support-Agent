"""Page Object for the HR Dashboard workspace (/hr)."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, Page


class HRDashboardPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def sidebar_nav(self) -> Locator:
        return self.page.get_by_role('navigation', name='Workspace navigation')

    @property
    def nav_overview(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name='Overview')

    @property
    def nav_leave(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name=re.compile(r'^Leave Requests'))

    @property
    def nav_tickets(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name=re.compile(r'^Support Tickets'))

    @property
    def nav_employees(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name=re.compile(r'^Employee Info'))

    @property
    def nav_documents(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name=re.compile(r'^Knowledge Base'))

    @property
    def sign_out_button(self) -> Locator:
        return self.page.locator('aside').get_by_role('button', name='Sign Out').first

    # Leave management
    @property
    def leave_search_input(self) -> Locator:
        return self.page.get_by_label('Search leave requests')

    @property
    def leave_decision_note_input(self) -> Locator:
        return self.page.locator('#hr-leave-decision-note')

    @property
    def confirm_approval_button(self) -> Locator:
        return self.page.get_by_role('button', name='Confirm Approval')

    @property
    def confirm_rejection_button(self) -> Locator:
        return self.page.get_by_role('button', name='Confirm Rejection')

    # Ticket management
    @property
    def ticket_search_input(self) -> Locator:
        return self.page.get_by_label('Search HR tickets')

    @property
    def ticket_status_select(self) -> Locator:
        return self.page.locator('#hr-ticket-status')

    @property
    def ticket_comment_input(self) -> Locator:
        return self.page.locator('#hr-ticket-comment')

    @property
    def save_ticket_button(self) -> Locator:
        return self.page.get_by_role('button', name='Save Ticket Update')

    def wait_until_loaded(self) -> None:
        self.page.get_by_role('heading', name='HR Operations Overview').wait_for(
            state='visible'
        )

    def open_leave_tab(self) -> None:
        self.nav_leave.click()
        self.page.get_by_role('heading', name='Leave Request Management').wait_for(
            state='visible'
        )

    def open_tickets_tab(self) -> None:
        self.nav_tickets.click()
        self.page.get_by_role('heading', name='HR Support Tickets').wait_for(
            state='visible'
        )

    def open_employees_tab(self) -> None:
        self.nav_employees.click()
        self.page.get_by_role('heading', name='Employee Information Directory').wait_for(
            state='visible'
        )

    def open_knowledge_base_tab(self) -> None:
        self.nav_documents.click()
        self.page.get_by_role('heading', name='RAG Knowledge Base Documents').wait_for(
            state='visible'
        )

    def logout(self) -> None:
        self.sign_out_button.click()
