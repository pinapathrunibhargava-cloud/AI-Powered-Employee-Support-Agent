"""Isolated ASGI backend runner for QA Stage 5 Playwright UI & E2E tests.

Runs FastAPI + Uvicorn strictly against ephemeral SQLite, temporary ChromaDB,
dummy test secrets, an offline deterministic embedder, and a scripted Groq
client double. Never reads root `.env`, never connects to MySQL, and never
makes external Groq API calls.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = PROJECT_ROOT / 'application' / 'backend'
QA_TESTS_ROOT = PROJECT_ROOT / 'qa-automation' / 'tests'

for path_item in (str(QA_TESTS_ROOT), str(BACKEND_ROOT)):
    if path_item not in sys.path:
        sys.path.insert(0, path_item)


def _configure_isolated_env(work_dir: Path, frontend_port: int) -> None:
    db_path = (work_dir / 'qa_stage5_ui.db').resolve()
    kb_dir = (work_dir / 'kb_storage').resolve()
    chroma_dir = (work_dir / 'chroma_db').resolve()
    kb_dir.mkdir(parents=True, exist_ok=True)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    os.environ['APP_ENV'] = 'test'
    os.environ['SEED_DEMO_DATA'] = 'true'
    os.environ['DATABASE_URL'] = f'sqlite:///{db_path.as_posix()}'
    os.environ['KB_STORAGE_DIR'] = str(kb_dir)
    os.environ['CHROMA_PERSIST_DIRECTORY'] = str(chroma_dir)
    os.environ['CHROMA_COLLECTION_NAME'] = 'qa_stage5_ui_collection'
    os.environ['JWT_SECRET_KEY'] = 'qa-stage5-isolated-ui-jwt-secret'
    os.environ['AGENT_ACTION_SIGNING_SECRET'] = 'qa-stage5-isolated-ui-hmac-secret'
    os.environ['GROQ_API_KEY'] = 'gsk_qa_stage5_offline_dummy_key'
    os.environ['CORS_ORIGINS'] = (
        f'http://127.0.0.1:{frontend_port},http://localhost:{frontend_port}'
    )


def _extract_last_user_text(messages: list[dict[str, Any]]) -> str:
    for msg in reversed(messages):
        if msg.get('role') == 'user':
            content = str(msg.get('content') or '')
            if 'User Question:\n' in content:
                return content.split('User Question:\n', 1)[1].strip()
            return content.strip()
    return ''


def _build_scripted_groq_client():
    from services.groq_service import (
        GroqAgentTurnResult,
        GroqToolCallRecord,
        GroqUpstreamError,
    )

    class ScriptedUiGroqClient:
        """Deterministic Groq double for Playwright UI workflow verification."""

        def generate_agent_turn(
            self,
            messages: list[dict[str, Any]],
            tools: list[dict[str, Any]] | None = None,
            tool_choice: str | None = 'auto',
        ) -> GroqAgentTurnResult:
            last_msg = messages[-1] if messages else {}
            if last_msg.get('role') == 'tool':
                raw_tool = str(last_msg.get('content') or '{}')
                try:
                    parsed = json.loads(raw_tool)
                except json.JSONDecodeError:
                    parsed = {'raw': raw_tool}
                if 'error' in parsed:
                    reply = f"I could not complete that request: {parsed['error']}"
                elif 'totalRemaining' in parsed:
                    reply = (
                        f"Your remaining leave balances are Annual: {parsed.get('annualRemaining')} days, "
                        f"Sick: {parsed.get('sickRemaining')} days, and Casual: {parsed.get('casualRemaining')} days "
                        f"(Total remaining: {parsed.get('totalRemaining')} of {parsed.get('totalEntitlement')} days)."
                    )
                else:
                    reply = 'I retrieved the requested workspace records for your account.'
                return GroqAgentTurnResult(
                    content=reply,
                    tool_calls=[],
                    raw_assistant_message={'role': 'assistant', 'content': reply},
                )

            user_text = _extract_last_user_text(messages)
            lower = user_text.lower()

            if '__simulate_backend_error__' in lower:
                raise GroqUpstreamError(
                    'Simulated assistant backend error for UI error-handling verification.',
                    status_code=503,
                )

            if 'leave balance' in lower or 'remaining' in lower and 'leave' in lower:
                call = GroqToolCallRecord(
                    id='call_ui_bal_1',
                    name='check_leave_balance',
                    arguments_json='{}',
                )
                return GroqAgentTurnResult(
                    content=None,
                    tool_calls=[call],
                    raw_assistant_message={
                        'role': 'assistant',
                        'tool_calls': [
                            {
                                'id': call.id,
                                'type': 'function',
                                'function': {'name': call.name, 'arguments': call.arguments_json},
                            }
                        ],
                    },
                )

            if ('submit' in lower or 'apply' in lower) and 'leave' in lower:
                if '2027-' in lower:
                    args = {
                        'leave_type': 'Casual Leave' if 'casual' in lower else 'Annual Leave',
                        'start_date': '2027-10-12',
                        'end_date': '2027-10-12',
                        'reason': 'Scheduled personal appointment requested via AI Assistant',
                    }
                    raw_args = json.dumps(args)
                    call = GroqToolCallRecord(
                        id='call_ui_leave_1',
                        name='submit_leave_request',
                        arguments_json=raw_args,
                    )
                    return GroqAgentTurnResult(
                        content=None,
                        tool_calls=[call],
                        raw_assistant_message={
                            'role': 'assistant',
                            'tool_calls': [
                                {
                                    'id': call.id,
                                    'type': 'function',
                                    'function': {'name': call.name, 'arguments': raw_args},
                                }
                            ],
                        },
                    )
                clarification = (
                    'To prepare your leave request, please include the leave type, '
                    'start and end dates (YYYY-MM-DD), and your reason for leave.'
                )
                return GroqAgentTurnResult(
                    content=clarification,
                    tool_calls=[],
                    raw_assistant_message={'role': 'assistant', 'content': clarification},
                )

            if 'leave' in lower or 'annual' in lower or 'policy' in lower or 'entitlement' in lower:
                grounded = (
                    'According to the Employee Leave Policy, full-time employees receive '
                    '16 days of annual leave entitlement per year: 8 days Annual Leave, '
                    '5 days Sick Leave, and 3 days Casual Leave.'
                )
                return GroqAgentTurnResult(
                    content=grounded,
                    tool_calls=[],
                    raw_assistant_message={'role': 'assistant', 'content': grounded},
                )

            fallback = (
                'I reviewed the approved company documents and can answer policy questions '
                'or assist with leave balances, leave requests, and HR support tickets.'
            )
            return GroqAgentTurnResult(
                content=fallback,
                tool_calls=[],
                raw_assistant_message={'role': 'assistant', 'content': fallback},
            )

    return ScriptedUiGroqClient()


def main() -> None:
    parser = argparse.ArgumentParser(description='Start isolated QA Stage 5 FastAPI server.')
    parser.add_argument('--work-dir', required=True)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--frontend-port', type=int, required=True)
    args = parser.parse_args()

    work_dir = Path(args.work_dir).resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(work_dir)

    _configure_isolated_env(work_dir, args.frontend_port)

    from core.config import get_settings
    get_settings.cache_clear()

    from sqlalchemy import select
    import models  # noqa: F401
    from db.base import Base
    from db.seed import seed_initial_data
    from db.session import SessionLocal, engine
    from models.employee import Employee
    from services import agent_service, embedding_service, indexing_service, knowledge_base_service, rag_service
    from stage4_support import OfflineTopicEmbedder

    offline_embedder = OfflineTopicEmbedder()
    embedding_service.get_embedding_service = lambda: offline_embedder
    indexing_service.get_embedding_service = lambda: offline_embedder
    rag_service.get_embedding_service = lambda: offline_embedder

    scripted_groq = _build_scripted_groq_client()
    agent_service.get_groq_chat_client = lambda: scripted_groq
    rag_service.get_groq_chat_client = lambda: scripted_groq

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_initial_data(db)
        hr_user = db.scalar(select(Employee).where(Employee.email == 'priya.sharma@acme-enterprise.demo'))
        if hr_user is not None:
            policy_content = (
                b'# Employee Leave Policy\n\n'
                b'Full-time employees receive 16 days total leave entitlement annually: '
                b'8 days Annual Leave, 5 days Sick Leave, and 3 days Casual Leave. '
                b'Annual leave requests require HR approval prior to deduction.\n'
            )
            knowledge_base_service.upload_and_process_document(
                db=db,
                hr_user=hr_user,
                filename='01_Employee_Leave_Policy.md',
                content=policy_content,
                category='Leave & Attendance',
                title='Employee Leave Policy (QA Baseline)',
                description='Isolated QA baseline leave policy document for UI RAG citation checks.',
            )

    from main import create_app
    import uvicorn

    app = create_app()
    uvicorn.run(app, host='127.0.0.1', port=args.port, log_level='warning')


if __name__ == '__main__':
    main()
