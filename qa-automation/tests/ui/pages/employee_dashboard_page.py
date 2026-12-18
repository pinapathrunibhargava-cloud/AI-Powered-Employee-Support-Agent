"""Page Object for the Employee Dashboard workspace (/employee)."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, Page


class EmployeeDashboardPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def sidebar_nav(self) -> Locator:
        return self.page.get_by_role('navigation', name='Workspace navigation')

    @property
    def nav_assistant(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name='AI Assistant')

    @property
    def nav_leave(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name=re.compile(r'Leave & Balances'))

    @property
    def nav_tickets(self) -> Locator:
        return self.sidebar_nav.get_by_role('button', name=re.compile(r'HR Support Tickets'))

    @property
    def sign_out_button(self) -> Locator:
        return self.page.locator('aside').get_by_role('button', name='Sign Out').first

    @property
    def quick_rail(self) -> Locator:
        return self.page.get_by_label('Employee quick access information')

    # Leave tab locators
    @property
    def leave_type_select(self) -> Locator:
        return self.page.locator('#leave-type-select')

    @property
    def leave_start_input(self) -> Locator:
        return self.page.locator('#leave-start-date')

    @property
    def leave_end_input(self) -> Locator:
        return self.page.locator('#leave-end-date')

    @property
    def leave_reason_input(self) -> Locator:
        return self.page.locator('#leave-reason-input')

    @property
    def submit_leave_button(self) -> Locator:
        return self.page.get_by_role('button', name='Submit Leave Request')

    # Tickets tab locators
    @property
    def ticket_category_select(self) -> Locator:
        return self.page.locator('#ticket-category-select')

    @property
    def ticket_priority_select(self) -> Locator:
        return self.page.locator('#ticket-priority-select')

    @property
    def ticket_subject_input(self) -> Locator:
        return self.page.locator('#ticket-subject-input')

    @property
    def ticket_description_input(self) -> Locator:
        return self.page.locator('#ticket-description-input')

    @property
    def submit_ticket_button(self) -> Locator:
        return self.page.get_by_role('button', name='Submit HR Ticket')

    def wait_until_loaded(self) -> None:
        self.page.get_by_role('heading', name='AI Employee Support Assistant').wait_for(
            state='visible'
        )

    def open_leave_section(self) -> None:
        self.nav_leave.click()
        self.page.get_by_role('heading', name='Leave Balance & Submitted Requests').wait_for(
            state='visible'
        )

    def open_tickets_section(self) -> None:
        self.nav_tickets.click()
        self.page.get_by_role('heading', name='Create HR Support Ticket').wait_for(
            state='visible'
        )

    def submit_leave_form(
        self,
        *,
        leave_type: str,
        start_date: str,
        end_date: str,
        reason: str,
    ) -> None:
        self.leave_type_select.select_option(leave_type)
        self.leave_start_input.fill(start_date)
        self.leave_end_input.fill(end_date)
        self.leave_reason_input.fill(reason)
        self.submit_leave_button.click()

    def logout(self) -> None:
        self.sign_out_button.click()
