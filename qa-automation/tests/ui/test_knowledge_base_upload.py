"""Playwright E2E tests for HR Knowledge Base document upload, validation, and inspection."""

from __future__ import annotations

from pathlib import Path
import uuid

from playwright.sync_api import Page, expect

from pages.hr_dashboard_page import HRDashboardPage
from pages.knowledge_base_page import KnowledgeBasePage
from pages.login_page import LoginPage


def test_knowledge_base_validation_upload_duplicate_inspect_and_cleanup(
    page: Page,
    tmp_path: Path,
) -> None:
    login_page = LoginPage(page)
    login_page.open()
    login_page.login('priya.sharma@acme-enterprise.demo', 'HrAdmin@2026')

    hr_page = HRDashboardPage(page)
    hr_page.wait_until_loaded()
    hr_page.open_knowledge_base_tab()

    kb_page = KnowledgeBasePage(page)

    # 1. Unsupported extension rejected cleanly
    bad_file = tmp_path / 'invalid_binary.exe'
    bad_file.write_bytes(b'MZ-not-supported')
    kb_page.stage_file(bad_file)
    expect(
        page.get_by_text(
            'Unsupported file format. Please upload a PDF, DOCX, Markdown (.md), or TXT document.'
        )
    ).to_be_visible()

    # 2. Empty 0-byte TXT rejected cleanly
    empty_file = tmp_path / 'empty_policy.txt'
    empty_file.write_bytes(b'')
    kb_page.stage_file(empty_file)
    expect(
        page.get_by_text(
            'The selected file is empty (0 bytes). Please choose a valid document.'
        )
    ).to_be_visible()

    # 3. Valid synthetic TXT upload processed and vector-indexed in isolated ChromaDB
    unique_suffix = uuid.uuid4().hex[:6]
    valid_filename = f'qa_stage5_travel_{unique_suffix}.txt'
    valid_title = f'QA Stage5 Travel Guidelines {unique_suffix}'
    valid_file = tmp_path / valid_filename
    valid_file.write_text(
        'Corporate Travel Guidelines (QA Synthetic Test Document)\n\n'
        'Employees traveling for project onboarding are eligible for standard daily per-diem '
        'reimbursement upon submitting itemized hotel and transit receipts within 14 days.\n',
        encoding='utf-8',
    )

    kb_page.upload_document(
        file_path=valid_file,
        category='HR Policies',
        title=valid_title,
        description='Synthetic temporary policy document for Stage 5 Playwright upload verification.',
    )

    expect(page.get_by_text(f'"{valid_title}" was processed under HR Policies')).to_be_visible()
    kb_page.search_input.fill(unique_suffix)
    first_row = page.locator('tbody tr', has_text=valid_title).first
    expect(first_row).to_be_visible()
    expect(first_row.get_by_text('Processed', exact=True)).to_be_visible()
    expect(first_row.get_by_text('Indexed', exact=True)).to_be_visible()

    # 4. Inspect Details drawer displays chunk metadata
    first_row.get_by_role('button', name=f'Inspect {valid_title}').click()
    details_box = page.get_by_label('Document details', exact=True)
    expect(details_box).to_be_visible()
    expect(details_box.get_by_text('Persisted Chunk Previews')).to_be_visible()
    page.get_by_role('button', name='Close document details').click()

    # 5. Duplicate filename upload creates a distinct versioned record (actual implemented behavior)
    dup_title = f'QA Stage5 Travel Guidelines Dup {unique_suffix}'
    kb_page.upload_document(
        file_path=valid_file,
        category='Company Policies',
        title=dup_title,
    )
    expect(page.get_by_text(f'"{dup_title}" was processed under Company Policies')).to_be_visible()
    expect(page.locator('tbody tr', has_text=unique_suffix)).to_have_count(2)

    # 6. Delete both synthetic temporary test documents
    for target_title in (dup_title, valid_title):
        row = page.locator('tbody tr', has_text=target_title).first
        row.get_by_role('button', name=f'Delete {target_title}').click()
        page.get_by_role('button', name='Confirm Delete').click()
        expect(page.locator('tbody tr', has_text=target_title)).to_have_count(0)
