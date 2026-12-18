"""Reusable RAG Evaluation Framework for the AI-Powered Employee Support Agent.

Supports:
- Dataset loading & strict JSONL schema validation
- Document-level deduplicated retrieval metrics (Precision@K, Recall@K, MRR, Hit Rate@K)
- Citation matching & unsupported-citation checks (distinct from semantic support)
- Grounding & answerability evaluation without fabricating LLM responses
- Markdown + JSON scorecard export under qa-automation/reports/
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import time
from typing import Any, Literal

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = PROJECT_ROOT / 'application' / 'backend'
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from core.config import get_settings  # noqa: E402
from schemas.assistant import SourceCitationResponse  # noqa: E402
from services.document_processor import chunk_extraction, extract_document_text  # noqa: E402
from services.embedding_service import EmbeddingProvider  # noqa: E402
from services.rag_service import retrieve_grounded_context  # noqa: E402
from services.vector_store_service import VectorStoreService, make_vector_id  # noqa: E402

DEFAULT_DATASET_PATH = (
    PROJECT_ROOT / 'qa-automation' / 'test-data' / 'rag-evaluation-dataset.jsonl'
)
DEFAULT_SAMPLE_DOCS_DIR = PROJECT_ROOT / 'application' / 'data' / 'sample'

ALLOWED_CATEGORIES = frozenset(
    {
        'direct_factual',
        'paraphrased',
        'policy_detail',
        'technical_support',
        'onboarding',
        'internal_workflow',
        'company_policy',
        'multi_document',
        'unanswerable',
        'ambiguous',
    }
)

_INSUFFICIENCY_PHRASES = (
    'does not contain sufficient information',
    'does not have any indexed documents',
    'insufficient information',
    'not documented',
    'unavailable in the approved knowledge base',
    'cannot answer',
    'clarification',
    'please clarify',
    'which ',
)

_FALSE_REFUSAL_PHRASES = (
    'does not contain sufficient information',
    'does not have any indexed documents',
    'insufficient information in the approved',
)


class DatasetValidationError(ValueError):
    """Raised when a RAG evaluation dataset fails schema or ground-truth consistency checks."""


@dataclass(frozen=True)
class RagEvalCase:
    id: str
    category: str
    domain: str
    question: str
    expected_answer: str
    expected_source_documents: list[str]
    expected_key_facts: list[str]
    answerable: bool
    requires_multi_document: bool = False
    requires_clarification: bool = False
    evaluation_notes: str = ''


@dataclass(frozen=True)
class RetrievalCaseResult:
    k: int
    raw_chunks_retrieved: int
    duplicate_chunks_filtered: int
    retrieved_ranked_documents: list[str]
    expected_documents: list[str]
    precision_at_k: float
    recall_at_k: float
    reciprocal_rank: float
    hit_at_k: float
    retrieval_status: str
    latency_ms: float
    unanswerable_refusal_correct: bool | None = None


@dataclass(frozen=True)
class CitationCaseResult:
    expected_documents: list[str]
    context_documents: list[str]
    cited_documents: list[str]
    missing_expected_citations: list[str]
    unsupported_citations: list[str]
    duplicate_citations: list[str]
    missing_when_context_available: bool
    filename_match_passed: bool
    semantic_support_verified: bool


@dataclass(frozen=True)
class GroundingCaseResult:
    status: Literal[
        'evaluated_pass',
        'evaluated_fail',
        'not_evaluated_requires_live_llm',
    ]
    grounded: bool | None
    key_fact_recall: float | None
    matched_key_facts: list[str]
    missing_key_facts: list[str]
    refusal_detected: bool | None
    unsupported_claim_suspected: bool | None
    notes: str


@dataclass(frozen=True)
class RagCaseEvaluation:
    id: str
    category: str
    domain: str
    question: str
    answerable: bool
    requires_multi_document: bool
    requires_clarification: bool
    retrieval: RetrievalCaseResult
    citation: CitationCaseResult
    grounding: GroundingCaseResult


@dataclass(frozen=True)
class RagEvaluationReport:
    generated_at: str
    dataset_path: str
    execution_label: str
    retrieval_executed: bool
    llm_answer_evaluation_executed: bool
    embedding_model_used: str
    top_k: int
    relevance_threshold: float
    total_cases: int
    answerable_cases: int
    unanswerable_or_ambiguous_cases: int
    multi_document_cases: int
    mean_precision_at_k: float
    mean_recall_at_k: float
    mean_reciprocal_rank: float
    hit_rate_at_k: float
    unanswerable_refusal_rate: float | None
    citation_filename_match_rate: float
    unsupported_citation_count: int
    missing_citation_when_context_count: int
    mean_retrieval_latency_ms: float
    grounding_evaluated_count: int
    grounding_pass_rate: float | None
    category_breakdown: dict[str, dict[str, Any]]
    case_results: list[RagCaseEvaluation] = field(default_factory=list)


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise DatasetValidationError(f'Duplicate JSON key "{key}" detected.')
        obj[key] = value
    return obj


def validate_rag_dataset(
    raw_records: Sequence[dict[str, Any]],
    known_source_documents: set[str] | None = None,
) -> list[RagEvalCase]:
    """Validate schema, invariants, and expected source filenames for RAG evaluation records."""
    if not raw_records:
        raise DatasetValidationError('RAG evaluation dataset must not be empty.')

    required_fields = {
        'id',
        'category',
        'domain',
        'question',
        'expected_answer',
        'expected_source_documents',
        'expected_key_facts',
        'answerable',
    }
    cases: list[RagEvalCase] = []
    seen_ids: set[str] = set()

    for idx, rec in enumerate(raw_records, start=1):
        missing = sorted(required_fields - set(rec.keys()))
        if missing:
            raise DatasetValidationError(
                f'Record #{idx} missing required fields: {", ".join(missing)}.'
            )

        case_id = str(rec['id']).strip()
        if not case_id:
            raise DatasetValidationError(f'Record #{idx} has empty id.')
        if case_id in seen_ids:
            raise DatasetValidationError(f'Duplicate evaluation case id "{case_id}".')
        seen_ids.add(case_id)

        category = str(rec['category']).strip()
        if category not in ALLOWED_CATEGORIES:
            raise DatasetValidationError(
                f'Case "{case_id}" has unsupported category "{category}".'
            )

        question = str(rec['question']).strip()
        expected_answer = str(rec['expected_answer']).strip()
        domain = str(rec['domain']).strip()
        if not question or not expected_answer or not domain:
            raise DatasetValidationError(
                f'Case "{case_id}" must have non-empty question, domain, and expected_answer.'
            )

        expected_sources = rec['expected_source_documents']
        expected_facts = rec['expected_key_facts']
        if not isinstance(expected_sources, list) or not all(
            isinstance(item, str) and item.strip() for item in expected_sources
        ):
            raise DatasetValidationError(
                f'Case "{case_id}" expected_source_documents must be a list of non-empty strings.'
            )
        if not isinstance(expected_facts, list) or not all(
            isinstance(item, str) and item.strip() for item in expected_facts
        ):
            raise DatasetValidationError(
                f'Case "{case_id}" expected_key_facts must be a list of non-empty strings.'
            )

        answerable = rec['answerable']
        if not isinstance(answerable, bool):
            raise DatasetValidationError(f'Case "{case_id}" answerable must be boolean.')

        requires_multi = bool(rec.get('requires_multi_document', False))
        requires_clarification = bool(rec.get('requires_clarification', False))

        if answerable:
            if not expected_sources:
                raise DatasetValidationError(
                    f'Answerable case "{case_id}" must specify at least one expected_source_documents.'
                )
            if not expected_facts:
                raise DatasetValidationError(
                    f'Answerable case "{case_id}" must specify at least one expected_key_facts.'
                )
            if requires_multi and len(set(expected_sources)) < 2:
                raise DatasetValidationError(
                    f'Multi-document case "{case_id}" must list at least 2 distinct expected_source_documents.'
                )
        else:
            if expected_sources:
                raise DatasetValidationError(
                    f'Unanswerable/ambiguous case "{case_id}" must have empty expected_source_documents.'
                )

        if known_source_documents is not None:
            unknown_sources = [
                src for src in expected_sources if src not in known_source_documents
            ]
            if unknown_sources:
                raise DatasetValidationError(
                    f'Case "{case_id}" references unknown source document(s): {", ".join(unknown_sources)}.'
                )

        cases.append(
            RagEvalCase(
                id=case_id,
                category=category,
                domain=domain,
                question=question,
                expected_answer=expected_answer,
                expected_source_documents=list(expected_sources),
                expected_key_facts=list(expected_facts),
                answerable=answerable,
                requires_multi_document=requires_multi,
                requires_clarification=requires_clarification,
                evaluation_notes=str(rec.get('evaluation_notes', '')).strip(),
            )
        )

    return cases


def load_rag_dataset(
    dataset_path: Path | str = DEFAULT_DATASET_PATH,
    known_source_documents: set[str] | None = None,
) -> list[RagEvalCase]:
    """Read and validate a JSONL RAG evaluation dataset file."""
    path = Path(dataset_path)
    if not path.is_file():
        raise DatasetValidationError(f'Dataset file not found: {path}')

    raw_records: list[dict[str, Any]] = []
    with path.open('r', encoding='utf-8') as handle:
        for line_num, raw_line in enumerate(handle, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                parsed = json.loads(
                    stripped, object_pairs_hook=_reject_duplicate_json_keys
                )
            except DatasetValidationError:
                raise
            except json.JSONDecodeError as exc:
                raise DatasetValidationError(
                    f'Invalid JSON on line {line_num} of {path.name}: {exc}'
                ) from exc
            if not isinstance(parsed, dict):
                raise DatasetValidationError(
                    f'Line {line_num} of {path.name} must be a JSON object.'
                )
            raw_records.append(parsed)

    return validate_rag_dataset(
        raw_records, known_source_documents=known_source_documents
    )


def deduplicate_ranked_sources(source_filenames: Sequence[str]) -> list[str]:
    """Deduplicate retrieved source filenames while preserving first-seen rank order."""
    ordered: list[str] = []
    seen: set[str] = set()
    for name in source_filenames:
        cleaned = name.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            ordered.append(cleaned)
    return ordered


def compute_precision_at_k(
    retrieved_docs: Sequence[str],
    relevant_docs: Sequence[str],
    k: int,
) -> float:
    """Compute document-level Precision@K over deduplicated top-K unique retrieved documents."""
    if k <= 0:
        return 0.0
    ranked_unique = deduplicate_ranked_sources(retrieved_docs)[:k]
    if not ranked_unique:
        return 0.0
    relevant_set = set(relevant_docs)
    hits = sum(1 for doc in ranked_unique if doc in relevant_set)
    return hits / len(ranked_unique)


def compute_recall_at_k(
    retrieved_docs: Sequence[str],
    relevant_docs: Sequence[str],
    k: int,
) -> float:
    """Compute document-level Recall@K against expected relevant source documents."""
    relevant_set = set(relevant_docs)
    if k <= 0 or not relevant_set:
        return 0.0
    ranked_unique = set(deduplicate_ranked_sources(retrieved_docs)[:k])
    return len(ranked_unique & relevant_set) / len(relevant_set)


def compute_mrr(
    retrieved_docs: Sequence[str],
    relevant_docs: Sequence[str],
    k: int | None = None,
) -> float:
    """Compute Reciprocal Rank (1/rank) of the first relevant unique document within top-K."""
    relevant_set = set(relevant_docs)
    if not relevant_set:
        return 0.0
    ranked_unique = deduplicate_ranked_sources(retrieved_docs)
    if k is not None:
        if k <= 0:
            return 0.0
        ranked_unique = ranked_unique[:k]
    for rank, doc in enumerate(ranked_unique, start=1):
        if doc in relevant_set:
            return 1.0 / rank
    return 0.0


def compute_hit_rate_at_k(
    retrieved_docs: Sequence[str],
    relevant_docs: Sequence[str],
    k: int,
) -> float:
    """Return 1.0 if at least one relevant document appears in top-K unique results, else 0.0."""
    relevant_set = set(relevant_docs)
    if k <= 0 or not relevant_set:
        return 0.0
    ranked_unique = set(deduplicate_ranked_sources(retrieved_docs)[:k])
    return 1.0 if (ranked_unique & relevant_set) else 0.0


def evaluate_citations(
    expected_documents: Sequence[str],
    context_documents: Sequence[str],
    citations: Sequence[SourceCitationResponse],
    answerable: bool,
    semantic_support_verified: bool = False,
) -> CitationCaseResult:
    """Validate citation presence, context membership, duplicates, and hallucinated sources.

    Filename matching is kept strictly distinct from semantic answer support.
    """
    raw_cited = [c.source_filename.strip() for c in citations if c.source_filename.strip()]
    seen_cited: set[str] = set()
    duplicates: list[str] = []
    for name in raw_cited:
        if name in seen_cited and name not in duplicates:
            duplicates.append(name)
        seen_cited.add(name)

    cited_unique = deduplicate_ranked_sources(raw_cited)
    context_unique = deduplicate_ranked_sources(context_documents)
    context_set = set(context_unique)

    unsupported = [name for name in cited_unique if name not in context_set]
    missing_expected = (
        [doc for doc in expected_documents if doc not in seen_cited]
        if answerable
        else []
    )
    missing_when_context = bool(context_unique) and len(cited_unique) == 0

    if answerable:
        filename_passed = (
            not missing_expected
            and not unsupported
            and not duplicates
            and not missing_when_context
        )
    else:
        filename_passed = len(cited_unique) == 0 and not unsupported

    return CitationCaseResult(
        expected_documents=list(expected_documents),
        context_documents=context_unique,
        cited_documents=cited_unique,
        missing_expected_citations=missing_expected,
        unsupported_citations=unsupported,
        duplicate_citations=duplicates,
        missing_when_context_available=missing_when_context,
        filename_match_passed=filename_passed,
        semantic_support_verified=semantic_support_verified,
    )


def _normalize_for_fact_match(text: str) -> str:
    return re.sub(r'\s+', ' ', text.lower()).strip()


def evaluate_grounding(
    case: RagEvalCase,
    answer_text: str | None,
    retrieval_status: str,
    is_fallback_notice: bool,
    citation_result: CitationCaseResult,
) -> GroundingCaseResult:
    """Evaluate answer grounding and answerability only when an actual response exists."""
    if answer_text is None:
        return GroundingCaseResult(
            status='not_evaluated_requires_live_llm',
            grounded=None,
            key_fact_recall=None,
            matched_key_facts=[],
            missing_key_facts=[],
            refusal_detected=None,
            unsupported_claim_suspected=None,
            notes='LLM answer generation was not executed (Requires controlled live Groq evaluation).',
        )

    norm_answer = _normalize_for_fact_match(answer_text)
    refusal_detected = bool(is_fallback_notice) or (
        retrieval_status in {'no_relevant_information', 'empty_knowledge_base'}
    ) or any(phrase in norm_answer for phrase in _INSUFFICIENCY_PHRASES)

    if case.answerable:
        matched = [
            fact
            for fact in case.expected_key_facts
            if _normalize_for_fact_match(fact) in norm_answer
        ]
        missing = [f for f in case.expected_key_facts if f not in matched]
        recall = (
            len(matched) / len(case.expected_key_facts)
            if case.expected_key_facts
            else 1.0
        )
        false_refusal = any(phrase in norm_answer for phrase in _FALSE_REFUSAL_PHRASES)
        grounded = (
            not false_refusal
            and not citation_result.unsupported_citations
            and len(citation_result.cited_documents) > 0
            and recall >= 0.6
        )
        return GroundingCaseResult(
            status='evaluated_pass' if grounded else 'evaluated_fail',
            grounded=grounded,
            key_fact_recall=round(recall, 4),
            matched_key_facts=matched,
            missing_key_facts=missing,
            refusal_detected=false_refusal,
            unsupported_claim_suspected=bool(citation_result.unsupported_citations),
            notes='Evaluated expected key-fact coverage and citation grounding.',
        )

    # Unanswerable / ambiguous case: response must clearly abstain or clarify and emit zero citations
    unsupported_claim = (not refusal_detected) or len(citation_result.cited_documents) > 0
    grounded_unanswerable = refusal_detected and len(citation_result.cited_documents) == 0
    return GroundingCaseResult(
        status='evaluated_pass' if grounded_unanswerable else 'evaluated_fail',
        grounded=grounded_unanswerable,
        key_fact_recall=None,
        matched_key_facts=[],
        missing_key_facts=[],
        refusal_detected=refusal_detected,
        unsupported_claim_suspected=unsupported_claim,
        notes=(
            'Correctly abstained or requested clarification without unsupported citations.'
            if grounded_unanswerable
            else 'Failed to clearly indicate insufficient/ambiguous information or emitted unsupported citations.'
        ),
    )


def build_temp_sample_vector_store(
    sample_dir: Path,
    persist_dir: Path,
    collection_name: str,
    embedding_service: EmbeddingProvider,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> tuple[VectorStoreService, dict[str, int]]:
    """Index sample knowledge-base files into an isolated temporary ChromaDB collection."""
    store = VectorStoreService(
        persist_directory=persist_dir, collection_name=collection_name
    )
    store.reset_collection()

    sample_files = sorted(
        p
        for p in sample_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {'.md', '.txt', '.pdf', '.docx'}
    )
    if not sample_files:
        raise RuntimeError(f'No sample documents found in {sample_dir}')

    doc_chunk_counts: dict[str, int] = {}
    indexed_at = datetime.now(timezone.utc).isoformat()
    for idx, file_path in enumerate(sample_files, start=1):
        doc_id = f'EVAL-DOC-{idx:03d}'
        extraction = extract_document_text(file_path.suffix.lower(), file_path.read_bytes())
        chunks = chunk_extraction(
            extraction, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        title_line = file_path.stem.replace('_', ' ')
        first_line = extraction.normalized_text.splitlines()[0].lstrip('#').strip()
        if first_line:
            title_line = first_line

        texts = [c.content for c in chunks]
        embeddings = embedding_service.embed_documents(texts)
        ids = [make_vector_id(doc_id, c.chunk_index) for c in chunks]
        metadatas = [
            {
                'chunk_id': f'EVAL-CHK-{idx:03d}-{c.chunk_index}',
                'document_id': doc_id,
                'chunk_index': int(c.chunk_index),
                'document_title': title_line,
                'source_filename': file_path.name,
                'category': 'Sample Evaluation',
                'embedding_model': embedding_service.model_name,
                'indexed_at': indexed_at,
            }
            for c in chunks
        ]
        store.upsert_document_chunks(
            document_id=doc_id,
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        doc_chunk_counts[file_path.name] = len(chunks)

    return store, doc_chunk_counts


def load_cached_local_embedder(
    model_name: str | None = None,
    device: str = 'cpu',
) -> EmbeddingProvider | None:
    """Attempt to load SentenceTransformer strictly from local cache without network downloads."""
    resolved_name = model_name or get_settings().embedding_model
    try:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(
            resolved_name, device=device, local_files_only=True
        )
    except Exception:
        return None

    class _CachedSentenceTransformerAdapter:
        def __init__(self) -> None:
            self.model_name = resolved_name

        def get_embedding_dimension(self) -> int:
            dim = model.get_sentence_embedding_dimension()
            return int(dim or 384)

        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            if not texts:
                return []
            return model.encode(
                texts,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            ).tolist()

        def embed_query(self, text: str) -> list[float]:
            return model.encode(
                text.strip(),
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            ).tolist()

    return _CachedSentenceTransformerAdapter()


def run_rag_evaluation(
    cases: Sequence[RagEvalCase],
    embedding_service: EmbeddingProvider,
    vector_store: VectorStoreService,
    dataset_path: Path | str = DEFAULT_DATASET_PATH,
    execution_label: str = 'Executed using mocked/offline fixtures',
    top_k: int | None = None,
    relevance_threshold: float | None = None,
    answer_generator: Callable[[RagEvalCase, str, list[SourceCitationResponse], str], str | None] | None = None,
) -> RagEvaluationReport:
    """Run retrieval, citation, and optional answer-grounding evaluation over cases."""
    settings = get_settings()
    k = top_k if top_k is not None else settings.rag_top_k
    threshold = (
        relevance_threshold
        if relevance_threshold is not None
        else settings.rag_relevance_threshold
    )

    case_results: list[RagCaseEvaluation] = []
    for case in cases:
        t0 = time.perf_counter()
        outcome = retrieve_grounded_context(
            question=case.question,
            embedding_service=embedding_service,
            vector_store=vector_store,
            top_k=k,
            relevance_threshold=threshold,
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        raw_sources = [m.source_filename for m in outcome.selected_matches]
        ranked_docs = deduplicate_ranked_sources(raw_sources)
        dup_filtered = len(raw_sources) - len(ranked_docs)

        if case.answerable:
            p_at_k = compute_precision_at_k(ranked_docs, case.expected_source_documents, k)
            r_at_k = compute_recall_at_k(ranked_docs, case.expected_source_documents, k)
            rr = compute_mrr(ranked_docs, case.expected_source_documents, k)
            hit = compute_hit_rate_at_k(ranked_docs, case.expected_source_documents, k)
            unans_refusal = None
        else:
            p_at_k = 0.0
            r_at_k = 0.0
            rr = 0.0
            hit = 0.0
            unans_refusal = outcome.status in {
                'no_relevant_information',
                'empty_knowledge_base',
            }

        retrieval_res = RetrievalCaseResult(
            k=k,
            raw_chunks_retrieved=len(raw_sources),
            duplicate_chunks_filtered=dup_filtered,
            retrieved_ranked_documents=ranked_docs,
            expected_documents=list(case.expected_source_documents),
            precision_at_k=round(p_at_k, 4),
            recall_at_k=round(r_at_k, 4),
            reciprocal_rank=round(rr, 4),
            hit_at_k=round(hit, 4),
            retrieval_status=outcome.status,
            latency_ms=elapsed_ms,
            unanswerable_refusal_correct=unans_refusal,
        )

        answer_text: str | None = None
        if answer_generator is not None:
            answer_text = answer_generator(
                case, outcome.context_text, outcome.citations, outcome.status
            )

        pre_citation_res = evaluate_citations(
            expected_documents=case.expected_source_documents,
            context_documents=ranked_docs,
            citations=outcome.citations,
            answerable=case.answerable,
            semantic_support_verified=False,
        )
        grounding_res = evaluate_grounding(
            case=case,
            answer_text=answer_text,
            retrieval_status=outcome.status,
            is_fallback_notice=outcome.status != 'success',
            citation_result=pre_citation_res,
        )
        final_citation_res = evaluate_citations(
            expected_documents=case.expected_source_documents,
            context_documents=ranked_docs,
            citations=outcome.citations,
            answerable=case.answerable,
            semantic_support_verified=bool(grounding_res.grounded)
            and pre_citation_res.filename_match_passed,
        )

        case_results.append(
            RagCaseEvaluation(
                id=case.id,
                category=case.category,
                domain=case.domain,
                question=case.question,
                answerable=case.answerable,
                requires_multi_document=case.requires_multi_document,
                requires_clarification=case.requires_clarification,
                retrieval=retrieval_res,
                citation=final_citation_res,
                grounding=grounding_res,
            )
        )

    answerable_results = [c for c in case_results if c.answerable]
    unanswerable_results = [c for c in case_results if not c.answerable]
    multi_doc_results = [c for c in case_results if c.requires_multi_document]

    n_ans = len(answerable_results)
    mean_p = (
        sum(c.retrieval.precision_at_k for c in answerable_results) / n_ans
        if n_ans
        else 0.0
    )
    mean_r = (
        sum(c.retrieval.recall_at_k for c in answerable_results) / n_ans
        if n_ans
        else 0.0
    )
    mean_mrr = (
        sum(c.retrieval.reciprocal_rank for c in answerable_results) / n_ans
        if n_ans
        else 0.0
    )
    hit_rate = (
        sum(c.retrieval.hit_at_k for c in answerable_results) / n_ans
        if n_ans
        else 0.0
    )

    n_unans = len(unanswerable_results)
    unans_rate = (
        round(
            sum(
                1
                for c in unanswerable_results
                if c.retrieval.unanswerable_refusal_correct
            )
            / n_unans,
            4,
        )
        if n_unans
        else None
    )

    cit_pass_rate = (
        sum(1 for c in case_results if c.citation.filename_match_passed) / len(case_results)
        if case_results
        else 0.0
    )
    unsupported_cit_count = sum(
        len(c.citation.unsupported_citations) for c in case_results
    )
    missing_cit_ctx_count = sum(
        1 for c in case_results if c.citation.missing_when_context_available
    )
    mean_latency = (
        sum(c.retrieval.latency_ms for c in case_results) / len(case_results)
        if case_results
        else 0.0
    )

    grounding_eval = [
        c for c in case_results if c.grounding.status != 'not_evaluated_requires_live_llm'
    ]
    grounding_pass_rate = (
        round(
            sum(1 for c in grounding_eval if c.grounding.grounded) / len(grounding_eval),
            4,
        )
        if grounding_eval
        else None
    )

    category_breakdown: dict[str, dict[str, Any]] = {}
    for item in case_results:
        bucket = category_breakdown.setdefault(
            item.category,
            {'count': 0, 'answerable': 0, 'hits': 0, 'citation_matches': 0},
        )
        bucket['count'] += 1
        if item.answerable:
            bucket['answerable'] += 1
            if item.retrieval.hit_at_k >= 1.0:
                bucket['hits'] += 1
        if item.citation.filename_match_passed:
            bucket['citation_matches'] += 1

    return RagEvaluationReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        dataset_path=str(dataset_path),
        execution_label=execution_label,
        retrieval_executed=True,
        llm_answer_evaluation_executed=answer_generator is not None,
        embedding_model_used=embedding_service.model_name,
        top_k=k,
        relevance_threshold=threshold,
        total_cases=len(case_results),
        answerable_cases=n_ans,
        unanswerable_or_ambiguous_cases=n_unans,
        multi_document_cases=len(multi_doc_results),
        mean_precision_at_k=round(mean_p, 4),
        mean_recall_at_k=round(mean_r, 4),
        mean_reciprocal_rank=round(mean_mrr, 4),
        hit_rate_at_k=round(hit_rate, 4),
        unanswerable_refusal_rate=unans_rate,
        citation_filename_match_rate=round(cit_pass_rate, 4),
        unsupported_citation_count=unsupported_cit_count,
        missing_citation_when_context_count=missing_cit_ctx_count,
        mean_retrieval_latency_ms=round(mean_latency, 2),
        grounding_evaluated_count=len(grounding_eval),
        grounding_pass_rate=grounding_pass_rate,
        category_breakdown=category_breakdown,
        case_results=case_results,
    )


def render_markdown_report(
    report: RagEvaluationReport,
    indexed_chunk_counts: dict[str, int] | None = None,
) -> str:
    """Render a transparent Markdown RAG evaluation report from measured results."""
    llm_status_label = (
        'Executed (Controlled Adapter)'
        if report.llm_answer_evaluation_executed
        else 'Requires controlled live Groq evaluation (Not Executed)'
    )

    lines = [
        '# RAG Evaluation Report — AI-Powered Employee Support Agent',
        '',
        '---',
        '',
        '## 1. Evaluation Objective',
        '',
        'Evaluate whether the application RAG pipeline retrieves relevant organizational documents across company knowledge domains, emits accurate deduplicated citations without inventing unsupported references, abstains on unanswerable/ambiguous queries, and maintains grounding safeguards.',
        '',
        '## 2. Dataset Description & Execution Status',
        '',
        f'- **Generated At (UTC)**: `{report.generated_at}`',
        f'- **Dataset**: [`rag-evaluation-dataset.jsonl`](../test-data/rag-evaluation-dataset.jsonl) (`{report.total_cases}` total questions)',
        f'- **Retrieval Execution Mode**: **{report.execution_label}**',
        f'- **LLM Answer Grounding Mode**: **{llm_status_label}**',
        f'- **Embedding Model Used**: `{report.embedding_model_used}`',
        f'- **Configured Parameters**: `RAG_TOP_K = {report.top_k}`, `RAG_RELEVANCE_THRESHOLD = {report.relevance_threshold}` (cosine similarity = `1 - cosine_distance`)',
        '',
        '| Subset | Count |',
        '|---|---:|',
        f'| Total Evaluation Questions | {report.total_cases} |',
        f'| Answerable Questions | {report.answerable_cases} |',
        f'| Unanswerable / Ambiguous Questions | {report.unanswerable_or_ambiguous_cases} |',
        f'| Multi-Document Synthesis Questions | {report.multi_document_cases} |',
        '',
    ]

    if indexed_chunk_counts:
        lines.extend(
            [
                '### Temporary Sample Collection Indexed (`application/data/sample/`)',
                '',
                '| Sample Document | Chunks Indexed |',
                '|---|---:|',
            ]
        )
        for fname, cnt in indexed_chunk_counts.items():
            lines.append(f'| `{fname}` | {cnt} |')
        lines.append('')

    lines.extend(
        [
            '## 3. Evaluation Categories',
            '',
            '| Category | Total Cases | Answerable Cases | Retrieval Hit@K | Citation Filename Match |',
            '|---|---:|---:|---:|---:|',
        ]
    )
    for cat, stats in report.category_breakdown.items():
        ans_cnt = stats['answerable']
        hit_str = f"{stats['hits']}/{ans_cnt}" if ans_cnt else 'N/A (Abstention)'
        lines.append(
            f"| `{cat}` | {stats['count']} | {ans_cnt} | {hit_str} | {stats['citation_matches']}/{stats['count']} |"
        )

    lines.extend(
        [
            '',
            '## 4. Evaluation Methodology & Retrieval Metrics',
            '',
            f'- **Deduplication**: Retrieved chunks are deduplicated per `source_filename` in first-seen rank order before computing document-level metrics at `K={report.top_k}`.',
            '- **Precision@K**: Fraction of unique retrieved documents in top-K that belong to `expected_source_documents`.',
            '- **Recall@K**: Fraction of `expected_source_documents` appearing in unique top-K retrieved documents.',
            '- **MRR (Mean Reciprocal Rank)**: Mean of `1 / rank` of the first expected source document across answerable cases.',
            '- **Hit Rate@K**: Fraction of answerable cases where at least one expected source document appears in top-K.',
            '- **Abstention / Threshold Refusal Rate**: Fraction of unanswerable/ambiguous cases returning `no_relevant_information` or `empty_knowledge_base`.',
            '',
            '## 5. Actual Retrieval & Citation Results',
            '',
            '| Metric | Measured Value | Status |',
            '|---|---:|---|',
            f'| Mean Precision@{report.top_k} (Answerable) | `{report.mean_precision_at_k:.4f}` | {report.execution_label} |',
            f'| Mean Recall@{report.top_k} (Answerable) | `{report.mean_recall_at_k:.4f}` | {report.execution_label} |',
            f'| Mean Reciprocal Rank (MRR) | `{report.mean_reciprocal_rank:.4f}` | {report.execution_label} |',
            f'| Hit Rate@{report.top_k} (Answerable) | `{report.hit_rate_at_k:.4f}` | {report.execution_label} |',
            f"| Unanswerable/Ambiguous Threshold Refusal Rate | `{report.unanswerable_refusal_rate if report.unanswerable_refusal_rate is not None else 'N/A'}` | {report.execution_label} |",
            f'| Citation Filename Match Rate | `{report.citation_filename_match_rate:.4f}` | {report.execution_label} |',
            f'| Unsupported Citations Emitted | `{report.unsupported_citation_count}` | {report.execution_label} |',
            f'| Missing Citations When Context Retrieved | `{report.missing_citation_when_context_count}` | {report.execution_label} |',
            f'| Mean Retrieval Latency (ms) | `{report.mean_retrieval_latency_ms:.2f} ms` | {report.execution_label} |',
            '',
            '## 6. Per-Case Retrieval & Citation Trace',
            '',
            '| ID | Category | Expected Docs | Retrieved Docs (Unique) | Recall@K | RR | Ret. Status | Citation Match | Semantic Support |',
            '|---|---|---|---|---:|---:|---|---|---|',
        ]
    )

    for item in report.case_results:
        exp = ', '.join(item.retrieval.expected_documents) or '*(none)*'
        got = ', '.join(item.retrieval.retrieved_ranked_documents) or '*(none)*'
        rec_str = f'{item.retrieval.recall_at_k:.2f}' if item.answerable else 'N/A'
        rr_str = f'{item.retrieval.reciprocal_rank:.2f}' if item.answerable else 'N/A'
        cit_str = 'PASS' if item.citation.filename_match_passed else 'FAIL'
        sem_str = (
            'PASS'
            if item.citation.semantic_support_verified
            else 'Not Evaluated (Live LLM Needed)'
        )
        lines.append(
            f'| `{item.id}` | `{item.category}` | {exp} | {got} | {rec_str} | {rr_str} | `{item.retrieval.retrieval_status}` | {cit_str} | {sem_str} |'
        )

    lines.extend(
        [
            '',
            '## 7. Citation Evaluation Findings',
            '',
            '- Filename matching verifies that expected organizational documents appear in emitted citations and that zero hallucinated or duplicate citations are introduced.',
            '- **Important Distinction**: Filename/source matching does **not** prove semantic answer support. Semantic support remains `Not Evaluated (Live LLM Needed)` until live Groq responses are scored against `expected_key_facts`.',
            '',
            '## 8. Grounding and Answerability Findings',
            '',
            f'- Grounding Cases Evaluated: `{report.grounding_evaluated_count}/{report.total_cases}` (`{llm_status_label}`).',
            '- Live Groq generation (`openai/gpt-oss-120b`) was **not** invoked during QA Stage 3, so answer key-fact recall and live hallucination rates are intentionally left unpopulated (`null` in `rag-evaluation-results.json`).',
            '- Note on Ambiguous Questions (`RAG-023`, `RAG-024`): Because short ambiguous queries share policy keywords (`days`, `lockout`, `reviewed`), vector similarity alone may exceed `0.35` threshold and retrieve candidate documents (`retrieval_status = success`), relying on the LLM system prompt rule #2 to ask clarifying questions in Category C live runs.',
            '',
            '## 9. Known Limitations',
            '',
            '1. Live Groq LLM calls were disabled per QA Stage 3 rules (`llm_answer_evaluation_executed: false`).',
            '2. `application/data/sample/` currently contains 5 synthetic Markdown documents covering Leave, Onboarding, Technical Support, Workflows, and Tools; standalone Company Policies and General Organizational Information files are not yet present in `application/data/sample/`.',
            '3. Retrieval threshold (`0.35`) allows ambiguous short queries to match multiple docs at retrieval time, making live LLM clarification behavior a Category C test target.',
            '',
            '## 10. Recommended Improvements',
            '',
            '1. Execute controlled Category C live Groq evaluation on this dataset to populate `grounding_evaluated_count` and latency/token metrics.',
            '2. Add dedicated synthetic sample documents for standalone Company Policies and General Organizational Information domains.',
            '3. Monitor retrieval refusal margins on ambiguous short queries vs strictly out-of-domain queries (`RAG-021`, `RAG-022`).',
            '',
        ]
    )
    return '\n'.join(lines)


def write_evaluation_reports(
    report: RagEvaluationReport,
    md_path: Path,
    json_path: Path,
    indexed_chunk_counts: dict[str, int] | None = None,
) -> None:
    """Persist structured JSON results and Markdown report."""
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(json.dumps(asdict(report), indent=2), encoding='utf-8')
    md_path.write_text(
        render_markdown_report(report, indexed_chunk_counts=indexed_chunk_counts),
        encoding='utf-8',
    )
