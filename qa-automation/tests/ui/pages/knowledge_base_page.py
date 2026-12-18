"""Page Object for the HR Knowledge Base Document Management panel."""

from __future__ import annotations

from pathlib import Path
from playwright.sync_api import Locator, Page


class KnowledgeBasePage:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def file_input(self) -> Locator:
        return self.page.locator('#rag-document-file-input')

    @property
    def title_input(self) -> Locator:
        return self.page.locator('#doc-title-input')

    @property
    def category_select(self) -> Locator:
        return self.page.locator('#doc-category-select')

    @property
    def description_input(self) -> Locator:
        return self.page.locator('#doc-description-input')

    @property
    def upload_button(self) -> Locator:
        return self.page.get_by_role('button', name='Upload to Knowledge Base')

    @property
    def search_input(self) -> Locator:
        return self.page.get_by_label('Search uploaded documents')

    @property
    def category_filter_select(self) -> Locator:
        return self.page.get_by_label('Filter documents by category')

    def stage_file(self, file_path: Path) -> None:
        self.file_input.set_input_files(str(file_path))

    def upload_document(
        self,
        *,
        file_path: Path,
        category: str,
        title: str | None = None,
        description: str | None = None,
    ) -> None:
        self.stage_file(file_path)
        self.category_select.select_option(category)
        if title is not None:
            self.title_input.fill(title)
        if description is not None:
            self.description_input.fill(description)
        self.upload_button.click()
