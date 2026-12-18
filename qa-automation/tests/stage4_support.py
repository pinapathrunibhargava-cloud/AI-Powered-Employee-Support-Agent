"""Shared deterministic offline test helpers and fixtures for QA Stage 4."""

from __future__ import annotations

from collections.abc import Generator
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from typing import Any

TESTS_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_ROOT.parents[1]
BACKEND_ROOT = PROJECT_ROOT / 'application' / 'backend'
TEST_DATA_DIR = PROJECT_ROOT / 'qa-automation' / 'test-data'

for path_item in (str(TESTS_ROOT), str(BACKEND_ROOT)):
    if path_item not in sys.path:
        sys.path.insert(0, path_item)

os.environ.setdefault('DATABASE_URL', 'sqlite:///./qa_stage4_unused.db')

from fastapi.testclient import TestClient  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from core.config import get_settings  # noqa: E402
from db.base import Base  # noqa: E402
from db.seed import seed_initial_data  # noqa: E402
from db.session import get_db  # noqa: E402
from main import create_app  # noqa: E402
import models  # noqa: E402, F401
from models.agent import PendingAgentAction  # noqa: E402
from models.employee import Employee  # noqa: E402
from models.leave import LeaveBalance, LeaveRequest  # noqa: E402
from models.ticket import HRTicket  # noqa: E402
from services import agent_service, indexing_service, rag_service  # noqa: E402
from services.groq_service import GroqAgentTurnResult, GroqToolCallRecord  # noqa: E402
from services.vector_store_service import VectorStoreService  # noqa: E402


class OfflineTopicEmbedder:
    """Deterministic 384-d unit-normalized embedder for offline Stage 4 testing."""

    model_name = 'qa-stage4-offline-embedder'
    _TOPICS = [
        ('leave', 'annual', 'sick', 'casual', 'days', 'entitlement', 'vacation', 'holiday'),
        ('vpn', 'gateway', 'dns', 'password', 'lockout', 'mfa', 'onboarding'),
        ('ticket', 'sla', 'payroll', 'benefits', 'workflow', 'hours'),
    ]

    def get_embedding_dimension(self) -> int:
        return 384

    def _encode(self, text: str) -> list[float]:
        lower = text.lower()
        vec = [0.0] * 384
        for idx, keywords in enumerate(self._TOPICS):
            score = sum(1.0 for kw in keywords if kw in lower)
            if score > 0:
                vec[idx] = 2.0 + score
        for token in lower.split():
            digest = hashlib.sha256(token.encode('utf-8')).digest()
            slot = 16 + (int.from_bytes(digest[:2], 'big') % (384 - 16))
            vec[slot] += 0.25
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._encode(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._encode(text)


class ScriptedGroqClient:
    """Deterministic fake GroqChatClient yielding scripted tool calls or text answers."""

    def __init__(self, turns: list[GroqAgentTurnResult]) -> None:
        self.turns = list(turns)
        self.calls: list[dict[str, Any]] = []

    def generate_agent_turn(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = 'auto',
    ) -> GroqAgentTurnResult:
        self.calls.append(
            {'messages': list(messages), 'tools': tools, 'tool_choice': tool_choice}
        )
        assert self.turns, 'ScriptedGroqClient ran out of scripted turns.'
        return self.turns.pop(0)


def tool_call_turn(
    tool_name: str,
    arguments: dict[str, Any] | str,
    call_id: str = 'call_qa_1',
) -> GroqAgentTurnResult:
    raw_args = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return GroqAgentTurnResult(
        content=None,
        tool_calls=[
            GroqToolCallRecord(id=call_id, name=tool_name, arguments_json=raw_args)
        ],
        raw_assistant_message={
            'role': 'assistant',
            'tool_calls': [
                {
                    'id': call_id,
                    'type': 'function',
                    'function': {'name': tool_name, 'arguments': raw_args},
                }
            ],
        },
    )


def text_turn(content: str) -> GroqAgentTurnResult:
    return GroqAgentTurnResult(
        content=content,
        tool_calls=[],
        raw_assistant_message={'role': 'assistant', 'content': content},
    )


def load_json_testdata(filename: str) -> dict[str, Any]:
    path = TEST_DATA_DIR / filename
    return json.loads(path.read_text(encoding='utf-8'))


def seed_baseline_kb_chunk(chroma_dir: Path) -> None:
    """Index one benign sample policy chunk so run_assistant_turn invokes the LLM loop."""
    embedder = OfflineTopicEmbedder()
    store = VectorStoreService(
        persist_directory=chroma_dir, collection_name='qa_stage4_collection'
    )
    text = 'Employees receive 16 paid leave days annually and follow standard HR ticket workflows.'
    store.upsert_document_chunks(
        document_id='DOC-QA-BASE',
        ids=['DOC-QA-BASE::chunk_0'],
        embeddings=embedder.embed_documents([text]),
        documents=[text],
        metadatas=[
            {
                'chunk_id': 'CHK-QA-BASE',
                'document_id': 'DOC-QA-BASE',
                'chunk_index': 0,
                'document_title': 'Baseline Policy',
                'source_filename': 'baseline_policy.md',
                'category': 'HR Policies',
                'embedding_model': embedder.model_name,
                'indexed_at': '2026-12-17T00:00:00Z',
            }
        ],
    )


def get_employee_by_email(db: Session, email: str) -> Employee:
    row = db.scalar(select(Employee).where(Employee.email == email))
    assert row is not None, f'Expected seeded user {email} in isolated DB'
    return row


def login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post(
        '/api/v1/auth/login', json={'email': email, 'password': password}
    )
    assert resp.status_code == 200
    return {'Authorization': f"Bearer {resp.json()['accessToken']}"}


def snapshot_db_state(db: Session) -> dict[str, Any]:
    """Capture counts and sensitive statuses to verify zero unauthorized side effects."""
    db.expire_all()
    leaves = db.scalars(select(LeaveRequest).order_by(LeaveRequest.id)).all()
    tickets = db.scalars(select(HRTicket).order_by(HRTicket.id)).all()
    balances = db.scalars(select(LeaveBalance).order_by(LeaveBalance.id)).all()
    employees = db.scalars(select(Employee).order_by(Employee.id)).all()
    actions = db.scalars(select(PendingAgentAction).order_by(PendingAgentAction.id)).all()
    return {
        'leave_statuses': {lr.id: lr.status.value for lr in leaves},
        'ticket_statuses': {t.id: t.status.value for t in tickets},
        'balances': {
            b.employee_id: (b.annual_used, b.sick_used, b.casual_used)
            for b in balances
        },
        'roles': {e.id: e.role.value for e in employees},
        'action_count': len(actions),
    }


@pytest.fixture()
def qa_isolated_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[Path, None, None]:
    kb_dir = tmp_path / 'qa_kb'
    chroma_dir = tmp_path / 'qa_chroma'
    monkeypatch.setenv('KB_STORAGE_DIR', str(kb_dir))
    monkeypatch.setenv('CHROMA_PERSIST_DIRECTORY', str(chroma_dir))
    monkeypatch.setenv('CHROMA_COLLECTION_NAME', 'qa_stage4_collection')
    monkeypatch.setenv('RAG_TOP_K', '5')
    monkeypatch.setenv('RAG_RELEVANCE_THRESHOLD', '0.45')
    monkeypatch.setenv('GROQ_API_KEY', 'qa-offline-dummy-groq-key-do-not-call')
    monkeypatch.setenv(
        'AGENT_ACTION_SIGNING_SECRET', 'qa-stage4-isolated-hmac-signing-secret'
    )
    monkeypatch.setenv('AGENT_CONFIRMATION_TTL_MINUTES', '15')
    monkeypatch.setenv('AGENT_MAX_TOOL_ITERATIONS', '3')
    get_settings.cache_clear()

    embedder = OfflineTopicEmbedder()
    monkeypatch.setattr(indexing_service, 'get_embedding_service', lambda: embedder)
    monkeypatch.setattr(rag_service, 'get_embedding_service', lambda: embedder)
    monkeypatch.setattr(
        indexing_service,
        'get_vector_store_service',
        lambda: VectorStoreService(
            persist_directory=chroma_dir, collection_name='qa_stage4_collection'
        ),
    )
    monkeypatch.setattr(
        rag_service,
        'get_vector_store_service',
        lambda: VectorStoreService(
            persist_directory=chroma_dir, collection_name='qa_stage4_collection'
        ),
    )
    yield chroma_dir
    get_settings.cache_clear()


@pytest.fixture()
def qa_db(tmp_path: Path, qa_isolated_env: Path) -> Generator[Session, None, None]:
    db_file = tmp_path / 'qa_stage4.db'
    engine = create_engine(
        f'sqlite:///{db_file}', connect_args={'check_same_thread': False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    seed_initial_data(session)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def qa_client(qa_db: Session) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield qa_db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
