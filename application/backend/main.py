from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.v1.router import api_v1_router
from core.config import get_settings
from core.exceptions import register_exception_handlers
from db.session import get_db
from schemas.common import HealthResponse


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version='0.2.0',
        description=(
            'Backend API foundation for the AI-Powered Employee Support Agent '
            '(Authentication, Employee Self-Service, Leave Management, and HR Tickets).'
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )

    register_exception_handlers(app)

    @app.get('/health', response_model=HealthResponse, tags=['Health'])
    def health(db: Session = Depends(get_db)) -> HealthResponse:
        db.execute(text('SELECT 1'))
        return HealthResponse(
            status='ok',
            database='connected',
            service='employee-support-backend',
        )

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
