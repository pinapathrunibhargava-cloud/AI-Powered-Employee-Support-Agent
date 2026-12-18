from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.v1.assistant import router as assistant_router
from api.v1.auth import router as auth_router
from api.v1.employees import employee_router, hr_employee_router
from api.v1.knowledge_base import router as knowledge_base_router
from api.v1.leave import employee_leave_router, hr_leave_router
from api.v1.tickets import employee_ticket_router, hr_ticket_router
from db.session import get_db
from schemas.common import HealthResponse

api_v1_router = APIRouter()


@api_v1_router.get('/health', response_model=HealthResponse, tags=['Health'])
def health_v1(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text('SELECT 1'))
    return HealthResponse(
        status='ok',
        database='connected',
        service='employee-support-backend',
    )


api_v1_router.include_router(auth_router)
api_v1_router.include_router(employee_router)
api_v1_router.include_router(employee_leave_router)
api_v1_router.include_router(employee_ticket_router)
api_v1_router.include_router(hr_employee_router)
api_v1_router.include_router(hr_leave_router)
api_v1_router.include_router(hr_ticket_router)
api_v1_router.include_router(knowledge_base_router)
api_v1_router.include_router(assistant_router)
