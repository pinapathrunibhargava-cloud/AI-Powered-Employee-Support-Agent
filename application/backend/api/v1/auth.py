from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.deps import get_current_user
from db.session import get_db
from models.employee import Employee
from schemas.auth import AuthUserResponse, LoginRequest, LoginResponse
from schemas.common import MessageResponse
from services import auth_service

router = APIRouter(prefix='/auth', tags=['Authentication'])


@router.post('/login', response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    """Authenticate an employee or HR account and issue a signed JWT."""
    return auth_service.authenticate_user(db, payload.email, payload.password)


@router.get('/me', response_model=AuthUserResponse)
def get_me(current_user: Employee = Depends(get_current_user)) -> AuthUserResponse:
    """Return the currently authenticated user's profile and authoritative role."""
    return auth_service.to_auth_user_response(current_user)


@router.post('/logout', response_model=MessageResponse)
def logout(_: Employee = Depends(get_current_user)) -> MessageResponse:
    """Acknowledge logout for an authenticated session."""
    return MessageResponse(message='Signed out successfully.')
