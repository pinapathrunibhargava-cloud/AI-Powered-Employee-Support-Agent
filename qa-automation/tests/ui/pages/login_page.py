"""Page Object for the LoginPage (/login)."""

from __future__ import annotations

import re
from playwright.sync_api import Locator, Page


class LoginPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def heading(self) -> Locator:
        return self.page.get_by_role('heading', name='Sign in to your account')

    @property
    def email_input(self) -> Locator:
        return self.page.locator('#login-email')

    @property
    def password_input(self) -> Locator:
        return self.page.locator('#login-password')

    @property
    def toggle_password_button(self) -> Locator:
        return self.page.get_by_role(
            'button', name=re.compile(r'^(Show password|Hide password)$')
        )

    @property
    def remember_me_checkbox(self) -> Locator:
        return self.page.get_by_label('Remember me on this device')

    @property
    def sign_in_button(self) -> Locator:
        return self.page.get_by_role('button', name='Sign In')

    def open(self) -> None:
        self.page.goto('/login')
        self.heading.wait_for(state='visible')

    def login(self, email: str, password: str, *, remember: bool = False) -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)
        if remember:
            self.remember_me_checkbox.check()
        self.sign_in_button.click()
