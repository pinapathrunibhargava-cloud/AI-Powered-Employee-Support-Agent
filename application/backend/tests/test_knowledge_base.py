from collections.abc import Generator
import io
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfWriter
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from core.config import get_settings
from db.base import Base
from db.seed import seed_initial_data
from models.knowledge_base import DocumentChunk, DocumentStatus, IndexingStatus, KnowledgeDocument
from services import document_processor
from services.vector_store_service import VectorStoreService
from tests.conftest import get_auth_headers


def _build_minimal_pdf(pages_text: list[str]) -> bytes:
    """Create a minimal valid multi-page PDF 1.4 containing extractable Helvetica text."""
    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    catalog_id = add_obj(b'')  # placeholder 1
    pages_id = add_obj(b'')  # placeholder 2
    font_id = add_obj(
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'
    )

    page_ids: list[int] = []
    for page_text in pages_text:
        escaped = (
            page_text.replace('\\', '\\\\')
            .replace('(', '\\(')
            .replace(')', '\\)')
        )
        lines = [line.strip() for line in escaped.split('\n') if line.strip()]
        stream_cmds = ['BT', '/F1 12 Tf', '72 720 Td']
        for idx, line in enumerate(lines):
            if idx > 0:
                stream_cmds.append('0 -16 Td')
            stream_cmds.append(f'({line}) Tj')
        stream_cmds.append('ET')
        stream_bytes = '\n'.join(stream_cmds).encode('latin-1', errors='replace')
        content_id = add_obj(
            f'<< /Length {len(stream_bytes)} >>\nstream\n'.encode('ascii')
            + stream_bytes
            + b'\nendstream'
        )
        page_id = add_obj(
            (
                f'<< /Type /Page /Parent {pages_id} 0 R '
                f'/MediaBox [0 0 612 792] '
                f'/Resources << /Font << /F1 {font_id} 0 R >> >> '
                f'/Contents {content_id} 0 R >>'
            ).encode('ascii')
        )
        page_ids.append(page_id)

    kids_str = ' '.join(f'{pid} 0 R' for pid in page_ids)
    objects[catalog_id - 1] = f'<< /Type /Catalog /Pages {pages_id} 0 R >>'.encode(
        'ascii'
    )
    objects[pages_id - 1] = (
        f'<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>'.encode(
            'ascii'
        )
    )

    buf = io.BytesIO()
    buf.write(b'%PDF-1.4\n')
    offsets = [0]
    for obj_num, body in enumerate(objects, start=1):
        offsets.append(buf.tell())
        buf.write(f'{obj_num} 0 obj\n'.encode('ascii'))
        buf.write(body)
        buf.write(b'\nendobj\n')

    xref_pos = buf.tell()
    buf.write(f'xref\n0 {len(objects) + 1}\n'.encode('ascii'))
    buf.write(b'0000000000 65535 f \n')
    for off in offsets[1:]:
        buf.write(f'{off:010d} 00000 n \n'.encode('ascii'))
    buf.write(
        (
            f'trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n'
            f'startxref\n{xref_pos}\n%%EOF\n'
        ).encode('ascii')
    )
    return buf.getvalue()


def _build_blank_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _build_docx(paragraphs: list[str]) -> bytes:
    doc = DocxDocument()
    for para in paragraphs:
        doc.add_paragraph(para)
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = 'Leave Category'
    table.rows[0].cells[1].text = 'Entitlement'
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


class _OfflineTestEmbedder:
    model_name = 'test-offline-minilm'

    def get_embedding_dimension(self) -> int:
        return 16

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] + [0.0] * 15 for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0] + [0.0] * 15


@pytest.fixture(autouse=True)
def isolated_kb_storage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[Path, None, None]:
    from services import indexing_service

    kb_dir = tmp_path / 'kb_data'
    chroma_dir = tmp_path / 'chroma_data'
    monkeypatch.setenv('KB_STORAGE_DIR', str(kb_dir))
    monkeypatch.setenv('CHROMA_PERSIST_DIRECTORY', str(chroma_dir))
    monkeypatch.setenv('KB_MAX_FILE_SIZE_MB', '1')
    monkeypatch.setenv('KB_CHUNK_SIZE', '300')
    monkeypatch.setenv('KB_CHUNK_OVERLAP', '60')
    get_settings.cache_clear()

    offline_embedder = _OfflineTestEmbedder()
    monkeypatch.setattr(
        indexing_service, 'get_embedding_service', lambda: offline_embedder
    )
    monkeypatch.setattr(
        indexing_service,
        'get_vector_store_service',
        lambda: VectorStoreService(
            persist_directory=chroma_dir, collection_name='test_kb_collection'
        ),
    )
    yield kb_dir
    get_settings.cache_clear()


def test_knowledge_base_rbac_and_auth(client) -> None:
    emp_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # Unauthenticated access rejected
    assert client.get('/api/v1/hr/knowledge-base/documents').status_code in {401, 403}
    assert (
        client.post(
            '/api/v1/hr/knowledge-base/documents',
            files={'file': ('policy.txt', b'hello policy', 'text/plain')},
            data={'category': 'HR Policies'},
        ).status_code
        in {401, 403}
    )

    # Employee rejected from all HR KB endpoints
    assert (
        client.get('/api/v1/hr/knowledge-base/documents', headers=emp_headers).status_code
        == 403
    )
    assert (
        client.post(
            '/api/v1/hr/knowledge-base/documents',
            headers=emp_headers,
            files={'file': ('policy.txt', b'hello policy', 'text/plain')},
            data={'category': 'HR Policies'},
        ).status_code
        == 403
    )

    # HR can list initially empty KB and upload a valid document
    empty_res = client.get('/api/v1/hr/knowledge-base/documents', headers=hr_headers)
    assert empty_res.status_code == 200
    assert empty_res.json()['total'] == 0

    upload_res = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('handbook.txt', b'Annual leave entitlement is 8 days.', 'text/plain')},
        data={'category': 'HR Policies', 'title': 'Leave Handbook'},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()['id']

    # Employee cannot inspect, delete, or retry HR-uploaded documents
    assert (
        client.get(
            f'/api/v1/hr/knowledge-base/documents/{doc_id}', headers=emp_headers
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f'/api/v1/hr/knowledge-base/documents/{doc_id}', headers=emp_headers
        ).status_code
        == 403
    )
    assert (
        client.post(
            f'/api/v1/hr/knowledge-base/documents/{doc_id}/retry', headers=emp_headers
        ).status_code
        == 403
    )


def test_supported_formats_extraction_chunking_and_overlap(
    client, db_session: Session, isolated_kb_storage: Path
) -> None:
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # 1. Multi-page PDF upload & extraction
    long_page1 = ' '.join(
        [f'Page one sentence {i} covers annual leave rules and notice periods.' for i in range(1, 10)]
    )
    long_page2 = ' '.join(
        [f'Page two sentence {i} explains medical certificates and emergency sick leave.' for i in range(1, 6)]
    )
    pdf_bytes = _build_minimal_pdf([long_page1, long_page2])

    pdf_res = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('Leave_Policy_2026.pdf', pdf_bytes, 'application/pdf')},
        data={
            'category': 'Leave & Attendance',
            'title': 'Leave Policy 2026',
            'description': 'Official employee leave rules.',
        },
    )
    assert pdf_res.status_code == 201
    pdf_data = pdf_res.json()
    assert pdf_data['status'] == 'Processed'
    assert pdf_data['fileFormat'] == 'PDF'
    assert pdf_data['pageCount'] == 2
    assert pdf_data['chunkCount'] >= 2
    assert pdf_data['hasExtractedText'] is True
    assert pdf_data['uploadedByName'] == 'Priya Sharma'
    assert 'kb_data' not in str(pdf_data)

    # Verify chunks persisted with metadata & deterministic sequential ordering
    pdf_chunks = list(
        db_session.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == pdf_data['id'])
            .order_by(DocumentChunk.chunk_index.asc())
        )
        .scalars()
        .all()
    )
    assert len(pdf_chunks) == pdf_data['chunkCount']
    assert [c.chunk_index for c in pdf_chunks] == list(range(len(pdf_chunks)))
    assert all(c.category == 'Leave & Attendance' for c in pdf_chunks)
    assert all(c.document_title == 'Leave Policy 2026' for c in pdf_chunks)
    assert all(c.source_filename == 'Leave_Policy_2026.pdf' for c in pdf_chunks)
    assert pdf_chunks[0].page_start == 1
    assert any(c.page_end == 2 for c in pdf_chunks)

    # Verify extracted file exists cleanly on persistent storage
    doc_row = db_session.get(KnowledgeDocument, pdf_data['id'])
    assert doc_row is not None
    assert (
        isolated_kb_storage / 'documents' / 'original' / doc_row.storage_filename
    ).is_file()
    assert doc_row.extracted_filename is not None
    assert (
        isolated_kb_storage / 'processed' / 'extracted' / doc_row.extracted_filename
    ).is_file()

    # 2. DOCX upload & extraction
    docx_bytes = _build_docx(
        [
            'Onboarding Checklist Overview',
            'New hires complete IT equipment verification on Day 1 and benefits enrollment by Day 7.',
        ]
    )
    docx_res = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={
            'file': (
                'Onboarding_Guide.docx',
                docx_bytes,
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            )
        },
        data={'category': 'Employee Onboarding'},
    )
    assert docx_res.status_code == 201
    assert docx_res.json()['status'] == 'Processed'
    assert docx_res.json()['fileFormat'] == 'DOCX'
    assert docx_res.json()['chunkCount'] >= 1

    # 3. TXT upload with messy whitespace normalization & overlap verification
    messy_txt = (
        'Paragraph   one\t\thas extra   spaces.\r\n\r\n\r\n\r\n'
        + ' '.join([f'Sentence {idx} describes IT VPN setup guidelines.' for idx in range(1, 14)])
    ).encode('cp1252')
    txt_res = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('VPN_Guidelines.txt', messy_txt, 'text/plain')},
        data={'category': 'Technical Support'},
    )
    assert txt_res.status_code == 201
    assert txt_res.json()['status'] == 'Processed'
    txt_chunks = list(
        db_session.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == txt_res.json()['id'])
            .order_by(DocumentChunk.chunk_index.asc())
        )
        .scalars()
        .all()
    )
    assert len(txt_chunks) >= 2
    assert '   ' not in txt_chunks[0].content
    # Overlap check: end of chunk 0 overlaps with start of chunk 1
    tail_words = txt_chunks[0].content.split()[-3:]
    assert any(word in txt_chunks[1].content for word in tail_words)

    # 4. Markdown upload preserving headings
    md_content = b'# Expense Policy\n\n## Meal Allowance\n\nEmployees may claim up to $45 during business travel.\n'
    md_res = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('expense_policy.md', md_content, 'text/markdown')},
        data={'category': 'Company Policies'},
    )
    assert md_res.status_code == 201
    assert md_res.json()['status'] == 'Processed'
    assert md_res.json()['fileFormat'] == 'Markdown'
    detail_res = client.get(
        f"/api/v1/hr/knowledge-base/documents/{md_res.json()['id']}",
        headers=hr_headers,
    )
    assert detail_res.status_code == 200
    assert '# Expense Policy' in detail_res.json()['chunksPreview'][0]['contentPreview']


def test_upload_validation_duplicates_and_path_traversal(
    client, db_session: Session, isolated_kb_storage: Path
) -> None:
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # Unsupported extension rejected
    bad_ext = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('malware.exe', b'MZfakebinary', 'application/octet-stream')},
        data={'category': 'Other'},
    )
    assert bad_ext.status_code == 422

    # Empty file rejected
    empty_file = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('empty.txt', b'', 'text/plain')},
        data={'category': 'HR Policies'},
    )
    assert empty_file.status_code == 422

    # Oversized file rejected (max configured to 1 MB in fixture)
    oversized = b'A' * (1024 * 1024 + 128)
    big_file = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('huge.txt', oversized, 'text/plain')},
        data={'category': 'HR Policies'},
    )
    assert big_file.status_code == 422

    # Spoofed PDF header rejected without saving files or DB rows
    spoof_pdf = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('fake.pdf', b'not really a pdf document', 'application/pdf')},
        data={'category': 'HR Policies'},
    )
    assert spoof_pdf.status_code == 422
    assert db_session.execute(select(KnowledgeDocument)).scalars().all() == []

    # Path traversal filename sanitized & duplicate filenames stored distinctly
    first = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('../../secret/holiday_list.txt', b'Jan 1 New Year.', 'text/plain')},
        data={'category': 'General Information'},
    )
    second = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('holiday_list.txt', b'Dec 25 Holiday.', 'text/plain')},
        data={'category': 'General Information'},
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()['id'] != second.json()['id']
    assert first.json()['originalFilename'] == 'holiday_list.txt'

    docs = db_session.execute(select(KnowledgeDocument)).scalars().all()
    assert len(docs) == 2
    assert len({d.storage_filename for d in docs}) == 2
    for doc in docs:
        saved_path = (
            isolated_kb_storage / 'documents' / 'original' / doc.storage_filename
        ).resolve()
        assert saved_path.is_relative_to(isolated_kb_storage.resolve())


def test_corrupted_pdf_scanned_pdf_retry_and_delete(
    client, db_session: Session, isolated_kb_storage: Path
) -> None:
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    # Scanned/blank PDF returns clear Failed status mentioning OCR limitation
    blank_res = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('scanned_scan.pdf', _build_blank_pdf(), 'application/pdf')},
        data={'category': 'HR Policies'},
    )
    assert blank_res.status_code == 201
    blank_data = blank_res.json()
    assert blank_data['status'] == 'Failed'
    assert blank_data['chunkCount'] == 0
    assert 'OCR' in (blank_data['processingError'] or '')

    # Corrupted PDF bytes with %PDF- signature handled gracefully as Failed
    corrupt_res = client.post(
        '/api/v1/hr/knowledge-base/documents',
        headers=hr_headers,
        files={'file': ('corrupt.pdf', b'%PDF-1.4\ncorrupted-xref-garbage', 'application/pdf')},
        data={'category': 'HR Policies'},
    )
    assert corrupt_res.status_code == 201
    assert corrupt_res.json()['status'] == 'Failed'
    assert corrupt_res.json()['processingError']

    # Simulate transient processing failure on valid file, then retry succeeds
    original_extract = document_processor.extract_document_text

    def fail_once(ext: str, content: bytes):
        raise document_processor.DocumentProcessingError('Transient parser failure')

    original_service_extract = None
    from services import knowledge_base_service

    original_service_extract = knowledge_base_service.extract_document_text
    knowledge_base_service.extract_document_text = fail_once
    try:
        failed_upload = client.post(
            '/api/v1/hr/knowledge-base/documents',
            headers=hr_headers,
            files={'file': ('retry_doc.txt', b'Remote work policy allows two days per week.', 'text/plain')},
            data={'category': 'Company Policies', 'title': 'Remote Work Policy'},
        )
    finally:
        knowledge_base_service.extract_document_text = original_service_extract

    assert failed_upload.status_code == 201
    retry_doc_id = failed_upload.json()['id']
    assert failed_upload.json()['status'] == 'Failed'

    # Retry now succeeds and produces persisted chunks
    retry_res = client.post(
        f'/api/v1/hr/knowledge-base/documents/{retry_doc_id}/retry',
        headers=hr_headers,
    )
    assert retry_res.status_code == 200
    assert retry_res.json()['status'] == 'Processed'
    assert retry_res.json()['chunkCount'] >= 1
    assert retry_res.json()['hasExtractedText'] is True

    # Verify list filter & search
    list_res = client.get(
        '/api/v1/hr/knowledge-base/documents?search=Remote', headers=hr_headers
    )
    assert list_res.status_code == 200
    assert list_res.json()['total'] == 1
    assert list_res.json()['items'][0]['id'] == retry_doc_id

    # Delete removes DB record, chunks, original file, and extracted artifact
    doc_record = db_session.get(KnowledgeDocument, retry_doc_id)
    assert doc_record is not None
    orig_path = (
        isolated_kb_storage / 'documents' / 'original' / doc_record.storage_filename
    )
    ext_path = (
        isolated_kb_storage / 'processed' / 'extracted' / (doc_record.extracted_filename or '')
    )
    assert orig_path.is_file()
    assert ext_path.is_file()

    del_res = client.delete(
        f'/api/v1/hr/knowledge-base/documents/{retry_doc_id}',
        headers=hr_headers,
    )
    assert del_res.status_code == 200
    assert not orig_path.exists()
    assert not ext_path.exists()
    assert (
        client.get(
            f'/api/v1/hr/knowledge-base/documents/{retry_doc_id}',
            headers=hr_headers,
        ).status_code
        == 404
    )
    assert (
        db_session.execute(
            select(DocumentChunk).where(DocumentChunk.document_id == retry_doc_id)
        )
        .scalars()
        .all()
        == []
    )


def test_knowledge_base_persistence_across_sessions(
    tmp_path: Path, isolated_kb_storage: Path
) -> None:
    """Verify documents and chunks survive closing and reopening database sessions."""
    from fastapi.testclient import TestClient
    from db.session import get_db
    from main import create_app

    db_file = tmp_path / 'persist_kb.db'
    engine = create_engine(
        f'sqlite:///{db_file}',
        connect_args={'check_same_thread': False},
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    seed_session = SessionLocal()
    seed_initial_data(seed_session)
    seed_session.close()

    def run_with_fresh_session() -> TestClient:
        app = create_app()

        def override_db():
            db = SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_db
        return TestClient(app)

    with run_with_fresh_session() as client_a:
        hr_headers = get_auth_headers(
            client_a, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
        )
        up = client_a.post(
            '/api/v1/hr/knowledge-base/documents',
            headers=hr_headers,
            files={'file': ('persisted_guide.md', b'# Onboarding\nDay 1 setup steps.', 'text/markdown')},
            data={'category': 'Employee Onboarding', 'title': 'Persisted Onboarding'},
        )
        assert up.status_code == 201
        doc_id = up.json()['id']

    # Re-instantiate app + session factory (simulating backend process restart)
    with run_with_fresh_session() as client_b:
        hr_headers = get_auth_headers(
            client_b, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
        )
        detail = client_b.get(
            f'/api/v1/hr/knowledge-base/documents/{doc_id}',
            headers=hr_headers,
        )
        assert detail.status_code == 200
        assert detail.json()['status'] == 'Processed'
        assert detail.json()['hasExtractedText'] is True
        assert len(detail.json()['chunksPreview']) >= 1

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
