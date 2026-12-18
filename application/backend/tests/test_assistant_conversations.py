from collections.abc import Generator
import json
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from core.config import get_settings
from models.agent import PendingActionStatus, PendingAgentAction
from models.conversation import AssistantConversation, AssistantMessage
from models.knowledge_base import DocumentChunk, DocumentStatus, IndexingStatus, KnowledgeDocument
from models.leave import LeaveRequest
from models.ticket import HRTicket
from services import agent_service, indexing_service, rag_service
from services.groq_service import GroqAgentTurnResult, GroqUpstreamError, GroqToolCallRecord
from services.vector_store_service import VectorStoreService
from tests.conftest import get_auth_headers
from tests.test_agent_orchestration import ScriptedGroqClient
from tests.test_rag_pipeline import SemanticTopicEmbedder

BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolated_conversation_agent_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[Path, None, None]:
    kb_dir = tmp_path / 'kb_conv'
    chroma_dir = tmp_path / 'chroma_conv'
    monkeypatch.setenv('KB_STORAGE_DIR', str(kb_dir))
    monkeypatch.setenv('CHROMA_PERSIST_DIRECTORY', str(chroma_dir))
    monkeypatch.setenv('CHROMA_COLLECTION_NAME', 'conv_test_collection')
    monkeypatch.setenv('RAG_TOP_K', '5')
    monkeypatch.setenv('RAG_RELEVANCE_THRESHOLD', '0.45')
    monkeypatch.setenv('GROQ_API_KEY', 'test-conv-groq-key')
    monkeypatch.setenv(
        'AGENT_ACTION_SIGNING_SECRET', 'test-conv-hmac-signing-secret'
    )
    monkeypatch.setenv('AGENT_CONFIRMATION_TTL_MINUTES', '15')
    monkeypatch.setenv('AGENT_MAX_TOOL_ITERATIONS', '3')
    get_settings.cache_clear()

    embedder = SemanticTopicEmbedder()
    monkeypatch.setattr(indexing_service, 'get_embedding_service', lambda: embedder)
    monkeypatch.setattr(rag_service, 'get_embedding_service', lambda: embedder)
    monkeypatch.setattr(
        indexing_service,
        'get_vector_store_service',
        lambda: VectorStoreService(
            persist_directory=chroma_dir, collection_name='conv_test_collection'
        ),
    )
    monkeypatch.setattr(
        rag_service,
        'get_vector_store_service',
        lambda: VectorStoreService(
            persist_directory=chroma_dir, collection_name='conv_test_collection'
        ),
    )
    yield chroma_dir
    get_settings.cache_clear()


def _seed_sample_rag_doc(db_session: Session, hr_id: str) -> None:
    doc = KnowledgeDocument(
        id='DOC-CONV-1',
        original_filename='01_Employee_Leave_Policy.md',
        storage_filename='conv-01_Employee_Leave_Policy.md',
        extracted_filename='conv-01.json',
        file_extension='.md',
        file_size_bytes=512,
        title='Employee Leave Policy',
        category='Leave & Attendance',
        description='Leave entitlements',
        uploaded_by_id=hr_id,
        status=DocumentStatus.PROCESSED,
        indexing_status=IndexingStatus.INDEXED,
        extracted_text_length=120,
        page_count=1,
        chunk_count=1,
    )
    chunk = DocumentChunk(
        id='CHK-CONV-1',
        document_id=doc.id,
        chunk_index=0,
        content='Full-time employees receive 8 Annual, 5 Sick, and 3 Casual leave days (16 total).',
        char_count=81,
        page_start=1,
        page_end=1,
        category='Leave & Attendance',
        document_title='Employee Leave Policy',
        source_filename='01_Employee_Leave_Policy.md',
    )
    db_session.add(doc)
    db_session.add(chunk)
    db_session.commit()
    indexing_service.index_document(db_session, doc.id)


def test_alembic_0005_upgrade_and_downgrade_isolated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mig_db = tmp_path / 'alembic_conv_check.db'
    db_url = f'sqlite:///{mig_db}'
    monkeypatch.setenv('DATABASE_URL', db_url)
    get_settings.cache_clear()

    cfg = Config(str(BACKEND_ROOT / 'alembic.ini'))
    cfg.set_main_option('script_location', str(BACKEND_ROOT / 'alembic'))
    cfg.set_main_option('sqlalchemy.url', db_url)

    command.upgrade(cfg, 'head')
    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert 'assistant_conversations' in tables
        assert 'assistant_messages' in tables
        assert 'pending_agent_actions' in tables
    finally:
        engine.dispose()

    command.downgrade(cfg, '0004_pending_agent_actions')
    engine = create_engine(db_url)
    try:
        tables_after = set(inspect(engine).get_table_names())
        assert 'assistant_conversations' not in tables_after
        assert 'assistant_messages' not in tables_after
        assert 'pending_agent_actions' in tables_after
    finally:
        engine.dispose()


def test_conversation_lifecycle_persistence_and_cascade_delete(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed_sample_rag_doc(db_session, 'hr-0208')
    emp_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )

    # 1. Create first conversation (empty -> default title)
    c1_res = client.post('/api/v1/assistant/conversations', headers=emp_headers)
    assert c1_res.status_code == 201
    c1 = c1_res.json()
    assert c1['title'] == 'New Support Conversation'
    assert c1['messages'] == []
    conv1_id = c1['id']

    # 2. Create second conversation with custom title
    c2_res = client.post(
        '/api/v1/assistant/conversations',
        headers=emp_headers,
        json={'title': 'VPN Help Thread'},
    )
    assert c2_res.status_code == 201
    conv2_id = c2_res.json()['id']

    # 3. Chat in conv1 -> persists user & assistant messages, citations, and auto-derives title (>42 chars truncated)
    long_prompt = 'How many casual leave days and sick leave days do full-time staff get annually?'
    scripted = ScriptedGroqClient(
        [
            GroqAgentTurnResult(
                content='Full-time employees receive 8 Annual, 5 Sick, and 3 Casual leave days (16 total).',
                tool_calls=[],
                raw_assistant_message={'role': 'assistant'},
            )
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: scripted)

    chat_res = client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'conversationId': conv1_id, 'message': long_prompt},
    )
    assert chat_res.status_code == 200
    chat_body = chat_res.json()
    assert chat_body['conversationId'] == conv1_id
    assert len(chat_body['citations']) == 1

    # 4. List conversations -> conv1 has newest updatedAt so appears first, messageCount == 2
    list_res = client.get('/api/v1/assistant/conversations', headers=emp_headers)
    assert list_res.status_code == 200
    summaries = list_res.json()
    assert [s['id'] for s in summaries] == [conv1_id, conv2_id]
    assert summaries[0]['title'] == f'{long_prompt[:42]}…'
    assert summaries[0]['messageCount'] == 2
    assert summaries[1]['title'] == 'VPN Help Thread'
    assert summaries[1]['messageCount'] == 0

    # 5. Retrieve conv1 -> messages returned chronologically (user then assistant) with citations
    detail_res = client.get(
        f'/api/v1/assistant/conversations/{conv1_id}', headers=emp_headers
    )
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail['id'] == conv1_id
    assert [m['role'] for m in detail['messages']] == ['user', 'assistant']
    assert detail['messages'][0]['content'] == long_prompt
    assert detail['messages'][1]['citations'][0]['sourceFilename'] == '01_Employee_Leave_Policy.md'

    # 6. Delete conv1 -> cascades to AssistantMessage rows
    del_res = client.delete(
        f'/api/v1/assistant/conversations/{conv1_id}', headers=emp_headers
    )
    assert del_res.status_code == 200
    assert del_res.json()['deletedId'] == conv1_id
    assert del_res.json()['cancelledPendingActions'] == 0

    assert (
        client.get(
            f'/api/v1/assistant/conversations/{conv1_id}', headers=emp_headers
        ).status_code
        == 404
    )
    remaining_msgs = db_session.scalars(
        select(AssistantMessage).where(AssistantMessage.conversation_id == conv1_id)
    ).all()
    assert remaining_msgs == []
    assert [s['id'] for s in client.get('/api/v1/assistant/conversations', headers=emp_headers).json()] == [conv2_id]


def test_cross_employee_isolation_and_hr_forbidden(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    arun_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    meera_headers = get_auth_headers(
        client, 'meera.nair@acme-enterprise.demo', 'Employee@2026'
    )
    hr_headers = get_auth_headers(
        client, 'priya.sharma@acme-enterprise.demo', 'HrAdmin@2026'
    )

    conv_id = client.post(
        '/api/v1/assistant/conversations',
        headers=arun_headers,
        json={'title': 'Private Medical Inquiry'},
    ).json()['id']

    # Meera cannot see Arun's conversation in list, cannot retrieve it, chat into it, or delete it
    assert client.get('/api/v1/assistant/conversations', headers=meera_headers).json() == []
    assert client.get(f'/api/v1/assistant/conversations/{conv_id}', headers=meera_headers).status_code == 403
    assert client.delete(f'/api/v1/assistant/conversations/{conv_id}', headers=meera_headers).status_code == 403
    assert (
        client.post(
            '/api/v1/assistant/chat',
            headers=meera_headers,
            json={'conversationId': conv_id, 'message': 'Leak history'},
        ).status_code
        == 403
    )

    # HR role is blocked from employee-only conversation endpoints
    assert client.get('/api/v1/assistant/conversations', headers=hr_headers).status_code == 403
    assert client.post('/api/v1/assistant/conversations', headers=hr_headers).status_code == 403
    assert client.get(f'/api/v1/assistant/conversations/{conv_id}', headers=hr_headers).status_code == 403
    assert client.delete(f'/api/v1/assistant/conversations/{conv_id}', headers=hr_headers).status_code == 403


def test_server_history_authoritative_eight_turn_limit_and_no_duplicate_on_error(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    emp_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    conv_id = client.post(
        '/api/v1/assistant/conversations', headers=emp_headers
    ).json()['id']

    # Simulate 5 successful exchanges (10 persisted messages -> exceeds 8-turn limit)
    for idx in range(1, 6):
        turn_llm = ScriptedGroqClient(
            [
                GroqAgentTurnResult(
                    content=f'Assistant answer {idx}',
                    tool_calls=[],
                    raw_assistant_message={'role': 'assistant'},
                )
            ]
        )
        monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: turn_llm)
        res = client.post(
            '/api/v1/assistant/chat',
            headers=emp_headers,
            json={
                'conversationId': conv_id,
                'message': f'Leave policy follow-up {idx}',
                # Inject fake history that MUST be ignored for persistent conversations
                'history': [{'role': 'user', 'content': 'INJECTED_FAKE_HISTORY'}],
            },
        )
        assert res.status_code == 200
        sent_contents = [m['content'] for m in turn_llm.calls[0]['messages']]
        assert not any('INJECTED_FAKE_HISTORY' in c for c in sent_contents)

    # Turn 6 verifies strictly 8 trailing server history turns are forwarded
    probe_llm = ScriptedGroqClient(
        [
            GroqAgentTurnResult(
                content='Assistant answer 6',
                tool_calls=[],
                raw_assistant_message={'role': 'assistant'},
            )
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: probe_llm)
    r6 = client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={
            'conversationId': conv_id,
            'message': 'Leave policy follow-up 6',
            'history': [{'role': 'user', 'content': 'TAMPERED_CLIENT_TURN'}],
        },
    )
    assert r6.status_code == 200
    # messages = [system] + 8 history turns + [current user] => 10 messages total
    groq_messages = probe_llm.calls[0]['messages']
    assert len(groq_messages) == 10
    history_slice = groq_messages[1:-1]
    assert len(history_slice) == 8
    assert history_slice[0]['content'] == 'Leave policy follow-up 2'
    assert history_slice[-1]['content'] == 'Assistant answer 5'
    assert not any('TAMPERED_CLIENT_TURN' in m['content'] for m in groq_messages)

    # Upstream Groq error must NOT persist an orphan user prompt
    count_before_err = len(
        client.get(
            f'/api/v1/assistant/conversations/{conv_id}', headers=emp_headers
        ).json()['messages']
    )

    class FailingGroqClient:
        def generate_agent_turn(self, *args, **kwargs):
            raise GroqUpstreamError('Temporary upstream outage')

    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: FailingGroqClient())
    err_res = client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'conversationId': conv_id, 'message': 'Retryable prompt'},
    )
    assert err_res.status_code == 502
    assert (
        len(
            client.get(
                f'/api/v1/assistant/conversations/{conv_id}', headers=emp_headers
            ).json()['messages']
        )
        == count_before_err
    )


def test_confirmation_receipt_persists_and_delete_cancels_only_pending_actions(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    emp_headers = get_auth_headers(
        client, 'arun.kumar@acme-enterprise.demo', 'Employee@2026'
    )
    leave_count_before = len(db_session.scalars(select(LeaveRequest)).all())
    ticket_count_before = len(db_session.scalars(select(HRTicket)).all())

    conv_id = client.post(
        '/api/v1/assistant/conversations', headers=emp_headers
    ).json()['id']

    # 1. Stage leave request draft -> confirm -> receipt persists & draft hydrates as 'confirmed'
    leave_draft_llm = ScriptedGroqClient(
        [
            GroqAgentTurnResult(
                content=None,
                tool_calls=[
                    GroqToolCallRecord(
                        id='call_lr_persist',
                        name='submit_leave_request',
                        arguments_json=json.dumps(
                            {
                                'leave_type': 'Casual Leave',
                                'start_date': '2027-06-15',
                                'end_date': '2027-06-15',
                                'reason': 'Personal appointment',
                            }
                        ),
                    )
                ],
                raw_assistant_message={'role': 'assistant'},
            )
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: leave_draft_llm)

    s1 = client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={
            'conversationId': conv_id,
            'message': 'Apply 1 day casual leave on 2027-06-15 for personal appointment.',
        },
    )
    assert s1.status_code == 200
    action1_id = s1.json()['pendingActionId']

    conf1 = client.post(
        '/api/v1/assistant/confirm',
        headers=emp_headers,
        json={'draftId': action1_id, 'confirmed': True, 'conversationId': conv_id},
    )
    assert conf1.status_code == 200
    created_leave_id = conf1.json()['createdRecordId']

    # Re-fetch conversation: 3 messages (user, draft, receipt), and draft hydrates live as 'confirmed'
    reloaded = client.get(
        f'/api/v1/assistant/conversations/{conv_id}', headers=emp_headers
    ).json()
    assert len(reloaded['messages']) == 3
    assert reloaded['messages'][1]['confirmationDraft']['status'] == 'confirmed'
    assert reloaded['messages'][1]['confirmationDraft']['createdRecordId'] == created_leave_id
    assert reloaded['messages'][2]['createdRecordId'] == created_leave_id

    # 2. Stage a second action (HR ticket) and leave it Pending, then DELETE conversation
    ticket_draft_llm = ScriptedGroqClient(
        [
            GroqAgentTurnResult(
                content=None,
                tool_calls=[
                    GroqToolCallRecord(
                        id='call_tkt_pending',
                        name='create_hr_support_ticket',
                        arguments_json=json.dumps(
                            {
                                'category': 'Payroll & Benefits',
                                'priority': 'Medium',
                                'subject': 'Form-16 inquiry',
                                'description': 'Need Form-16 download instructions.',
                            }
                        ),
                    )
                ],
                raw_assistant_message={'role': 'assistant'},
            )
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: ticket_draft_llm)

    s2 = client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={'conversationId': conv_id, 'message': 'Create ticket for Form-16 inquiry'},
    )
    assert s2.status_code == 200
    action2_id = s2.json()['pendingActionId']

    # Delete conversation -> MUST cancel pending action2, NEVER execute it, and preserve executed leave1
    del_res = client.delete(
        f'/api/v1/assistant/conversations/{conv_id}', headers=emp_headers
    )
    assert del_res.status_code == 200
    assert del_res.json()['cancelledPendingActions'] == 1

    action1_row = db_session.get(PendingAgentAction, action1_id)
    action2_row = db_session.get(PendingAgentAction, action2_id)
    assert action1_row is not None and action1_row.status == PendingActionStatus.EXECUTED
    assert action2_row is not None and action2_row.status == PendingActionStatus.CANCELLED

    # Confirming cancelled action from deleted conversation is rejected & does not recreate conversation
    replay_confirm = client.post(
        '/api/v1/assistant/confirm',
        headers=emp_headers,
        json={'draftId': action2_id, 'confirmed': True, 'conversationId': conv_id},
    )
    assert replay_confirm.status_code == 422
    assert db_session.get(AssistantConversation, conv_id) is None
    assert len(db_session.scalars(select(LeaveRequest)).all()) == leave_count_before + 1
    assert len(db_session.scalars(select(HRTicket)).all()) == ticket_count_before


def test_explicit_cancel_persists_receipt_and_hydrates_cancelled_draft(
    client, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    emp_headers = get_auth_headers(
        client, 'rohan.verma@acme-enterprise.demo', 'Employee@2026'
    )
    conv_id = client.post(
        '/api/v1/assistant/conversations', headers=emp_headers
    ).json()['id']

    draft_llm = ScriptedGroqClient(
        [
            GroqAgentTurnResult(
                content=None,
                tool_calls=[
                    GroqToolCallRecord(
                        id='call_cancel_draft',
                        name='submit_leave_request',
                        arguments_json=json.dumps(
                            {
                                'leave_type': 'Sick Leave',
                                'start_date': '2027-07-02',
                                'end_date': '2027-07-02',
                                'reason': 'Medical checkup',
                            }
                        ),
                    )
                ],
                raw_assistant_message={'role': 'assistant'},
            )
        ]
    )
    monkeypatch.setattr(agent_service, 'get_groq_chat_client', lambda: draft_llm)

    chat_res = client.post(
        '/api/v1/assistant/chat',
        headers=emp_headers,
        json={
            'conversationId': conv_id,
            'message': 'Apply 1 day sick leave on 2027-07-02 for medical checkup.',
        },
    )
    assert chat_res.status_code == 200
    action_id = chat_res.json()['pendingActionId']

    cancel_res = client.post(
        f'/api/v1/assistant/actions/{action_id}/cancel',
        headers=emp_headers,
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()['draftStatus'] == 'cancelled'

    detail = client.get(
        f'/api/v1/assistant/conversations/{conv_id}', headers=emp_headers
    ).json()
    assert len(detail['messages']) == 3
    assert detail['messages'][1]['confirmationDraft']['status'] == 'cancelled'
    assert detail['messages'][2]['responseType'] == 'cancelled_action'
    assert 'cancelled' in detail['messages'][2]['content'].lower()
