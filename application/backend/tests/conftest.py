from collections.abc import Generator
import os
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# Ensure test runs do not require a live MySQL instance unless explicitly configured
os.environ.setdefault('DATABASE_URL', 'sqlite:///./test_backend.db')

from fastapi.testclient import TestClient  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from db.base import Base  # noqa: E402
from db.seed import seed_initial_data  # noqa: E402
from db.session import get_db  # noqa: E402
from main import create_app  # noqa: E402
import models  # noqa: E402, F401


@pytest.fixture()
def db_session(tmp_path: Path) -> Generator[Session, None, None]:
    db_file = tmp_path / 'test_suite.db'
    engine = create_engine(
        f'sqlite:///{db_file}',
        connect_args={'check_same_thread': False},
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
def client(db_session: Session) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def get_auth_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(
        '/api/v1/auth/login',
        json={'email': email, 'password': password},
    )
    assert response.status_code == 200
    token = response.json()['accessToken']
    return {'Authorization': f'Bearer {token}'}
