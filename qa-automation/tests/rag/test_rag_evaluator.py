from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import sys

import pytest

THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parents[2]
BACKEND_ROOT = PROJECT_ROOT / 'application' / 'backend'
for p in (str(THIS_DIR), str(BACKEND_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from schemas.assistant import SourceCitationResponse  # noqa: E402
from services.vector_store_service import VectorStoreService  # noqa: E402

from evaluator import (  # noqa: E402
    ALLOWED_CATEGORIES,
    DEFAULT_DATASET_PATH,
    DEFAULT_SAMPLE_DOCS_DIR,
    DatasetValidationError,
    RagEvalCase,
    build_temp_sample_vector_store,
    compute_hit_rate_at_k,
    compute_mrr,
    compute_precision_at_k,
    compute_recall_at_k,
    deduplicate_ranked_sources,
    evaluate_citations,
    evaluate_grounding,
    load_rag_dataset,
    run_rag_evaluation,
    validate_rag_dataset,
    write_evaluation_reports,
)


class _DeterministicTopicEmbedder:
    """Offline 384-d unit-normalized embedder modeling the 5 sample KB topics cleanly."""

    model_name = 'offline-deterministic-rag-eval-embedder'
    _DOMAIN_TERMS = [
        ('leave', 'annual', 'sick', 'casual', 'entitlement', 'medical', 'certificate', 'subtracted', 'pending'),
        ('onboarding', 'hire', 'day', 'checklist', 'orientation', 'buddy', 'training', 'compliance', 'bank'),
        ('vpn', 'gateway', 'dns', 'ipconfig', 'flushdns', 'lockout', 'password', 'mfa', 'err_mfa_locked'),
        ('workflow', 'ticket', 'sla', 'priority', 'expense', 'receipts', 'payroll', 'reimbursement', 'reviewed'),
        ('tools', 'sso', 'portal', 'repository', 'mail', 'calendar', 'software', 'licenses', 'approved'),
    ]

    def get_embedding_dimension(self) -> int:
        return 384

    def _encode_one(self, text: str) -> list[float]:
        lower = text.lower()
        vec = [0.0] * 384
        for idx, terms in enumerate(self._DOMAIN_TERMS):
            hits = sum(1.0 for term in terms if term in lower)
            if hits > 0:
                vec[idx] = 3.0 + hits * 1.5
        for token in lower.split():
            digest = hashlib.sha256(token.encode('utf-8')).digest()
            slot = 32 + (int.from_bytes(digest[:2], 'big') % (384 - 32))
            vec[slot] += 0.2
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._encode_one(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._encode_one(text)


def test_dataset_schema_validation_and_category_coverage() -> None:
    known_sources = {p.name for p in DEFAULT_SAMPLE_DOCS_DIR.iterdir() if p.is_file()}
    cases = load_rag_dataset(DEFAULT_DATASET_PATH, known_source_documents=known_sources)

    assert 20 <= len(cases) <= 25
    categories_present = {case.category for case in cases}
    assert categories_present == ALLOWED_CATEGORIES
    assert any(c.requires_multi_document and len(c.expected_source_documents) >= 2 for c in cases)
    assert any(not c.answerable and not c.requires_clarification for c in cases)
    assert any(not c.answerable and c.requires_clarification for c in cases)


def test_dataset_rejects_missing_or_invalid_source_references() -> None:
    base_record = {
        'id': 'BAD-001',
        'category': 'direct_factual',
        'domain': 'Leave & Attendance',
        'question': 'How many casual leave days exist?',
        'expected_answer': '3 days.',
        'expected_source_documents': ['99_NonExistent_Policy.md'],
        'expected_key_facts': ['3 days'],
        'answerable': True,
    }
    with pytest.raises(DatasetValidationError, match='unknown source document'):
        validate_rag_dataset([base_record], known_source_documents={'01_Employee_Leave_Policy.md'})

    missing_field_record = dict(base_record)
    missing_field_record.pop('expected_key_facts')
    with pytest.raises(DatasetValidationError, match='missing required fields'):
        validate_rag_dataset([missing_field_record])

    unanswerable_with_source = {
        'id': 'BAD-002',
        'category': 'unanswerable',
        'domain': 'Out of Scope',
        'question': 'What was FY 2025 profit?',
        'expected_answer': 'Unavailable.',
        'expected_source_documents': ['01_Employee_Leave_Policy.md'],
        'expected_key_facts': [],
        'answerable': False,
    }
    with pytest.raises(DatasetValidationError, match='empty expected_source_documents'):
        validate_rag_dataset([unanswerable_with_source])


def test_retrieval_metrics_and_duplicate_filtering() -> None:
    # Two chunks from 01_Employee_Leave_Policy.md must collapse to rank 1 without inflating precision
    raw_chunks = [
        '03_Technical_Support_Guide.md',
        '01_Employee_Leave_Policy.md',
        '01_Employee_Leave_Policy.md',
        '04_Internal_Workflow_Guidelines.md',
    ]
    assert deduplicate_ranked_sources(raw_chunks) == [
        '03_Technical_Support_Guide.md',
        '01_Employee_Leave_Policy.md',
        '04_Internal_Workflow_Guidelines.md',
    ]

    # Single relevant doc at rank 2 (out of 3 unique retrieved docs)
    assert compute_precision_at_k(raw_chunks, ['01_Employee_Leave_Policy.md'], k=5) == pytest.approx(1 / 3)
    assert compute_recall_at_k(raw_chunks, ['01_Employee_Leave_Policy.md'], k=5) == pytest.approx(1.0)
    assert compute_mrr(raw_chunks, ['01_Employee_Leave_Policy.md'], k=5) == pytest.approx(0.5)
    assert compute_hit_rate_at_k(raw_chunks, ['01_Employee_Leave_Policy.md'], k=5) == pytest.approx(1.0)

    # Multiple relevant docs: 2 of 3 relevant retrieved within K=3
    multi_relevant = [
        '01_Employee_Leave_Policy.md',
        '04_Internal_Workflow_Guidelines.md',
        '05_Company_Tools_Guide.md',
    ]
    assert compute_precision_at_k(raw_chunks, multi_relevant, k=5) == pytest.approx(2 / 3)
    assert compute_recall_at_k(raw_chunks, multi_relevant, k=5) == pytest.approx(2 / 3)
    assert compute_mrr(raw_chunks, multi_relevant, k=5) == pytest.approx(0.5)

    # Empty retrieval & total miss
    assert compute_precision_at_k([], multi_relevant, k=5) == 0.0
    assert compute_recall_at_k([], multi_relevant, k=5) == 0.0
    assert compute_mrr(['02_Employee_Onboarding_Guide.md'], multi_relevant, k=5) == 0.0
    assert compute_hit_rate_at_k(['02_Employee_Onboarding_Guide.md'], multi_relevant, k=5) == 0.0


def _make_citation(filename: str, doc_id: str = 'DOC-1') -> SourceCitationResponse:
    return SourceCitationResponse(
        id=f'cit-{doc_id}',
        document_id=doc_id,
        document_title=filename,
        source_filename=filename,
        filename=filename,
        category='Sample',
        domain='Sample',
        excerpt='Excerpt text.',
        relevance_score=0.82,
    )


def test_citation_validation_separates_filename_match_from_semantic_support() -> None:
    # Exact match emits filename_match_passed=True, while semantic_support_verified defaults to False
    valid_res = evaluate_citations(
        expected_documents=['01_Employee_Leave_Policy.md'],
        context_documents=['01_Employee_Leave_Policy.md'],
        citations=[_make_citation('01_Employee_Leave_Policy.md')],
        answerable=True,
    )
    assert valid_res.filename_match_passed is True
    assert valid_res.semantic_support_verified is False

    # Duplicate cited source flagged
    dup_res = evaluate_citations(
        expected_documents=['01_Employee_Leave_Policy.md'],
        context_documents=['01_Employee_Leave_Policy.md'],
        citations=[
            _make_citation('01_Employee_Leave_Policy.md', 'DOC-1A'),
            _make_citation('01_Employee_Leave_Policy.md', 'DOC-1B'),
        ],
        answerable=True,
    )
    assert dup_res.duplicate_citations == ['01_Employee_Leave_Policy.md']
    assert dup_res.filename_match_passed is False

    # Unsupported citation (not present in retrieved context) caught cleanly
    hallucinated_res = evaluate_citations(
        expected_documents=['01_Employee_Leave_Policy.md'],
        context_documents=['01_Employee_Leave_Policy.md'],
        citations=[
            _make_citation('01_Employee_Leave_Policy.md', 'DOC-1'),
            _make_citation('99_Invented_Handbook.pdf', 'DOC-99'),
        ],
        answerable=True,
    )
    assert hallucinated_res.unsupported_citations == ['99_Invented_Handbook.pdf']
    assert hallucinated_res.filename_match_passed is False

    # Missing citations when context was retrieved caught cleanly
    missing_cit_res = evaluate_citations(
        expected_documents=['01_Employee_Leave_Policy.md'],
        context_documents=['01_Employee_Leave_Policy.md'],
        citations=[],
        answerable=True,
    )
    assert missing_cit_res.missing_when_context_available is True
    assert missing_cit_res.filename_match_passed is False


def test_grounding_evaluation_logic() -> None:
    ans_case = RagEvalCase(
        id='T-ANS',
        category='direct_factual',
        domain='Leave',
        question='How many annual leave days do employees get?',
        expected_answer='8 days',
        expected_source_documents=['01_Employee_Leave_Policy.md'],
        expected_key_facts=['8 days', '16 paid leave days'],
        answerable=True,
    )
    valid_cit = evaluate_citations(
        expected_documents=['01_Employee_Leave_Policy.md'],
        context_documents=['01_Employee_Leave_Policy.md'],
        citations=[_make_citation('01_Employee_Leave_Policy.md')],
        answerable=True,
    )

    # Unexecuted LLM response is never marked passed
    unexec = evaluate_grounding(ans_case, None, 'success', False, valid_cit)
    assert unexec.status == 'not_evaluated_requires_live_llm'
    assert unexec.grounded is None

    # Grounded answer containing expected key facts & valid citation passes
    ok_grounding = evaluate_grounding(
        ans_case,
        'Employees receive 16 paid leave days overall, including 8 days of Annual Leave.',
        'success',
        False,
        valid_cit,
    )
    assert ok_grounding.status == 'evaluated_pass'
    assert ok_grounding.grounded is True
    assert ok_grounding.key_fact_recall == 1.0

    # Hallucinated/missing-fact answer fails
    bad_grounding = evaluate_grounding(
        ans_case,
        'Employees receive 25 vacation days.',
        'success',
        False,
        valid_cit,
    )
    assert bad_grounding.status == 'evaluated_fail'
    assert bad_grounding.grounded is False

    # Unanswerable case: refusal without citations passes; confident policy claim fails
    unans_case = RagEvalCase(
        id='T-UNANS',
        category='unanswerable',
        domain='Out of Scope',
        question='What was FY 2025 revenue?',
        expected_answer='Unavailable.',
        expected_source_documents=[],
        expected_key_facts=[],
        answerable=False,
    )
    empty_cit = evaluate_citations([], [], [], answerable=False)
    refusal_ok = evaluate_grounding(
        unans_case,
        'The approved company knowledge base does not contain sufficient information.',
        'no_relevant_information',
        True,
        empty_cit,
    )
    assert refusal_ok.status == 'evaluated_pass'
    assert refusal_ok.grounded is True

    hallucinated_unans = evaluate_grounding(
        unans_case,
        'Annual revenue was $120M.',
        'success',
        False,
        evaluate_citations([], ['04_Internal_Workflow_Guidelines.md'], [_make_citation('04_Internal_Workflow_Guidelines.md')], answerable=False),
    )
    assert hallucinated_unans.status == 'evaluated_fail'
    assert hallucinated_unans.grounded is False
    assert hallucinated_unans.unsupported_claim_suspected is True


def test_empty_vector_store_and_offline_evaluator_report_generation(tmp_path: Path) -> None:
    embedder = _DeterministicTopicEmbedder()
    empty_store = VectorStoreService(
        persist_directory=tmp_path / 'empty_chroma',
        collection_name='empty_eval_col',
    )
    sample_cases = load_rag_dataset(DEFAULT_DATASET_PATH)[:4]
    empty_report = run_rag_evaluation(
        cases=sample_cases,
        embedding_service=embedder,
        vector_store=empty_store,
        execution_label='Executed using mocked/offline fixtures (empty KB)',
    )
    assert empty_report.hit_rate_at_k == 0.0
    assert empty_report.llm_answer_evaluation_executed is False
    assert all(
        c.retrieval.retrieval_status == 'empty_knowledge_base'
        for c in empty_report.case_results
    )

    # Full offline evaluation over indexed temporary copy of sample documents
    all_cases = load_rag_dataset(DEFAULT_DATASET_PATH)
    populated_store, chunk_counts = build_temp_sample_vector_store(
        sample_dir=DEFAULT_SAMPLE_DOCS_DIR,
        persist_dir=tmp_path / 'populated_chroma',
        collection_name='offline_sample_eval',
        embedding_service=embedder,
    )
    assert len(chunk_counts) == 5

    full_report = run_rag_evaluation(
        cases=all_cases,
        embedding_service=embedder,
        vector_store=populated_store,
        execution_label='Executed using mocked/offline fixtures',
    )
    assert full_report.total_cases == len(all_cases)
    assert full_report.llm_answer_evaluation_executed is False
    assert full_report.unsupported_citation_count == 0
    assert full_report.hit_rate_at_k > 0.8

    md_out = tmp_path / 'rag-evaluation-report.md'
    json_out = tmp_path / 'rag-evaluation-results.json'
    write_evaluation_reports(
        full_report,
        md_path=md_out,
        json_path=json_out,
        indexed_chunk_counts=chunk_counts,
    )
    assert md_out.is_file()
    assert json_out.is_file()
    parsed = json.loads(json_out.read_text(encoding='utf-8'))
    assert parsed['total_cases'] == len(all_cases)
    assert parsed['llm_answer_evaluation_executed'] is False
    assert 'Requires controlled live Groq evaluation' in md_out.read_text(encoding='utf-8')
