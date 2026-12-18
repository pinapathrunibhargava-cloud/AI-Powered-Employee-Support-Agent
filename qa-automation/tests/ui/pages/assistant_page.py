"""Page Object for the Employee AI Assistant Workspace."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, Page


class AssistantPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def workspace_section(self) -> Locator:
        return self.page.get_by_role('region', name='AI Support Assistant')

    @property
    def message_input(self) -> Locator:
        return self.page.locator('#assistant-message-input')

    @property
    def send_button(self) -> Locator:
        return self.page.get_by_role('button', name='Send message')

    @property
    def new_conversation_button(self) -> Locator:
        return self.page.get_by_role('button', name='New Conversation', exact=True)

    @property
    def loading_banner(self) -> Locator:
        return self.page.get_by_text('Searching company knowledge base and preparing response...')

    @property
    def confirm_submit_button(self) -> Locator:
        return self.page.get_by_role('button', name='Confirm & Submit')

    @property
    def cancel_draft_button(self) -> Locator:
        return self.page.get_by_role('button', name='Cancel')

    @property
    def source_references_toggle(self) -> Locator:
        return self.page.get_by_role('button', name=re.compile(r'^Source References'))

    def send_message(self, text: str) -> None:
        self.message_input.fill(text)
        self.send_button.click()
