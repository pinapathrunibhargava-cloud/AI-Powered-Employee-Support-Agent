from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal
import uuid

from core.config import get_settings
from core.exceptions import BusinessRuleError
from schemas.assistant import (
    AssistantChatResponse,
    AssistantHistoryTurn,
    SourceCitationResponse,
)
from services.embedding_service import EmbeddingProvider, get_embedding_service
from services.groq_service import GroqChatClient, get_groq_chat_client
from services.vector_store_service import (
    VectorSearchMatch,
    VectorStoreService,
    get_vector_store_service,
)

MAX_CONTEXT_CHARS = 8000
MAX_CHUNKS_PER_DOCUMENT_PRIMARY = 2

RetrievalStatus = Literal[
    'success', 'no_relevant_information', 'empty_knowledge_base'
]


@dataclass(frozen=True)
class RagRetrievalOutcome:
    status: RetrievalStatus
    selected_matches: list[VectorSearchMatch]
    context_text: str
    citations: list[SourceCitationResponse]


def _sanitize_untrusted_text(text: str) -> str:
    """Neutralize delimiter spoofing inside retrieved chunks."""
    return (
        text.replace('<<<UNTRUSTED_DOCUMENT_CONTENT>>>', '[DELIM]')
        .replace('<<<END_UNTRUSTED_DOCUMENT_CONTENT>>>', '[END_DELIM]')
        .strip()
    )


def _select_diverse_matches(
    matches: list[VectorSearchMatch],
    top_k: int,
) -> list[VectorSearchMatch]:
    """Select top_k threshold-passing chunks while avoiding single-doc crowding when alternatives exist."""
    primary: list[VectorSearchMatch] = []
    overflow: list[VectorSearchMatch] = []
    counts: dict[str, int] = {}

    for match in matches:
        seen = counts.get(match.document_id, 0)
        if seen < MAX_CHUNKS_PER_DOCUMENT_PRIMARY:
            primary.append(match)
            counts[match.document_id] = seen + 1
        else:
            overflow.append(match)

    selected = primary[:top_k]
    if len(selected) < top_k:
        selected.extend(overflow[: top_k - len(selected)])
    return selected


def _format_page_label(
    page_start: int | None,
    page_end: int | None,
) -> str | None:
    if page_start is None:
        return None
    if page_end is None or page_end == page_start:
        return f'Page {page_start}'
    return f'Pages {page_start}–{page_end}'


def build_rag_context_and_citations(
    matches: list[VectorSearchMatch],
    max_context_chars: int = MAX_CONTEXT_CHARS,
) -> tuple[str, list[SourceCitationResponse]]:
    """Build bounded untrusted-content context and deduplicated citations only for included chunks."""
    blocks: list[str] = []
    included_matches: list[VectorSearchMatch] = []
    total_chars = 0

    for idx, match in enumerate(matches, start=1):
        safe_content = _sanitize_untrusted_text(match.content)
        page_label = _format_page_label(match.page_start, match.page_end)
        block_lines = [
            f'[SOURCE {idx}]',
            f'Document Title: {match.document_title}',
            f'Filename: {match.source_filename}',
            f'Category: {match.category}',
        ]
        if page_label:
            block_lines.append(f'Location: {page_label}')
        block_lines.extend(
            [
                '<<<UNTRUSTED_DOCUMENT_CONTENT>>>',
                safe_content,
                '<<<END_UNTRUSTED_DOCUMENT_CONTENT>>>',
            ]
        )
        block = '\n'.join(block_lines)

        if blocks and total_chars + len(block) + 2 > max_context_chars:
            break
        blocks.append(block)
        included_matches.append(match)
        total_chars += len(block) + 2

    context_text = '\n\n'.join(blocks)
    citations = build_deduplicated_citations(included_matches)
    return context_text, citations


def build_deduplicated_citations(
    included_matches: list[VectorSearchMatch],
) -> list[SourceCitationResponse]:
    """Deduplicate citations per document while merging page ranges and keeping top excerpt."""
    by_doc: dict[str, list[VectorSearchMatch]] = {}
    ordered_doc_ids: list[str] = []

    for match in included_matches:
        if match.document_id not in by_doc:
            by_doc[match.document_id] = []
            ordered_doc_ids.append(match.document_id)
        by_doc[match.document_id].append(match)

    citations: list[SourceCitationResponse] = []
    for doc_id in ordered_doc_ids:
        doc_matches = by_doc[doc_id]
        top_match = max(doc_matches, key=lambda m: m.score)
        pages = [
            p
            for m in doc_matches
            for p in (m.page_start, m.page_end)
            if p is not None
        ]
        page_start = min(pages) if pages else None
        page_end = max(pages) if pages else None
        section = _format_page_label(page_start, page_end)

        clean_excerpt = ' '.join(top_match.content.split())
        if len(clean_excerpt) > 220:
            clean_excerpt = f'{clean_excerpt[:217]}...'

        citations.append(
            SourceCitationResponse(
                id=f'cit-{doc_id}',
                document_id=doc_id,
                document_title=top_match.document_title,
                source_filename=top_match.source_filename,
                filename=top_match.source_filename,
                category=top_match.category,
                domain=top_match.category,
                page_start=page_start,
                page_end=page_end,
                chunk_index=top_match.chunk_index,
                section=section,
                excerpt=clean_excerpt,
                relevance_score=round(max(0.0, top_match.score), 4),
            )
        )
    return citations


def retrieve_grounded_context(
    question: str,
    category: str | None = None,
    embedding_service: EmbeddingProvider | None = None,
    vector_store: VectorStoreService | None = None,
    top_k: int | None = None,
    relevance_threshold: float | None = None,
) -> RagRetrievalOutcome:
    settings = get_settings()
    resolved_top_k = top_k if top_k is not None else settings.rag_top_k
    resolved_threshold = (
        relevance_threshold
        if relevance_threshold is not None
        else settings.rag_relevance_threshold
    )

    embedder = embedding_service or get_embedding_service()
    store = vector_store or get_vector_store_service()

    if store.count_vectors() == 0:
        return RagRetrievalOutcome(
            status='empty_knowledge_base',
            selected_matches=[],
            context_text='',
            citations=[],
        )

    query_embedding = embedder.embed_query(question)
    candidate_k = max(resolved_top_k * 2, resolved_top_k)
    candidates = store.query_similar(
        query_embedding=query_embedding,
        top_k=candidate_k,
        category=category,
    )

    relevant = [m for m in candidates if m.score >= resolved_threshold]
    if not relevant:
        return RagRetrievalOutcome(
            status='no_relevant_information',
            selected_matches=[],
            context_text='',
            citations=[],
        )

    selected = _select_diverse_matches(relevant, top_k=resolved_top_k)
    context_text, citations = build_rag_context_and_citations(selected)
    if not context_text or not citations:
        return RagRetrievalOutcome(
            status='no_relevant_information',
            selected_matches=[],
            context_text='',
            citations=[],
        )

    return RagRetrievalOutcome(
        status='success',
        selected_matches=selected,
        context_text=context_text,
        citations=citations,
    )


def answer_employee_question(
    question: str,
    history: list[AssistantHistoryTurn] | None = None,
    category: str | None = None,
    embedding_service: EmbeddingProvider | None = None,
    vector_store: VectorStoreService | None = None,
    groq_client: GroqChatClient | None = None,
) -> AssistantChatResponse:
    cleaned_question = question.strip()
    if not cleaned_question:
        raise BusinessRuleError('Please enter a non-empty question.')
    if len(cleaned_question) > 2000:
        raise BusinessRuleError('Question must not exceed 2000 characters.')

    outcome = retrieve_grounded_context(
        question=cleaned_question,
        category=category,
        embedding_service=embedding_service,
        vector_store=vector_store,
    )
    now = datetime.now(timezone.utc)
    msg_id = f'msg-{uuid.uuid4().hex[:10]}'

    if outcome.status == 'empty_knowledge_base':
        fallback_msg = (
            'The approved organizational knowledge base does not have any indexed documents yet. '
            'Please try again once HR uploads and indexes company policy guides, or open an HR support ticket for direct assistance.'
        )
        return AssistantChatResponse(
            id=msg_id,
            role='assistant',
            answer=fallback_msg,
            content=fallback_msg,
            timestamp=now,
            citations=[],
            used_knowledge_base=False,
            retrieval_status='empty_knowledge_base',
            is_fallback_notice=True,
        )

    if outcome.status == 'no_relevant_information':
        fallback_msg = (
            'The approved company knowledge base does not contain sufficient information to answer this question reliably. '
            'If you need assistance with a policy exception or an undocumented inquiry, please submit an HR support ticket.'
        )
        return AssistantChatResponse(
            id=msg_id,
            role='assistant',
            answer=fallback_msg,
            content=fallback_msg,
            timestamp=now,
            citations=[],
            used_knowledge_base=False,
            retrieval_status='no_relevant_information',
            is_fallback_notice=True,
        )

    llm = groq_client or get_groq_chat_client()
    history_payload = (
        [{'role': turn.role, 'content': turn.content} for turn in history]
        if history
        else None
    )
    answer_text = llm.generate_rag_answer(
        question=cleaned_question,
        context_text=outcome.context_text,
        history=history_payload,
    )

    return AssistantChatResponse(
        id=msg_id,
        role='assistant',
        answer=answer_text,
        content=answer_text,
        timestamp=now,
        citations=outcome.citations,
        used_knowledge_base=True,
        retrieval_status='success',
        is_fallback_notice=False,
    )
