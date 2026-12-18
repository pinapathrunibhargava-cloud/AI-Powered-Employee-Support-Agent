from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.exceptions import AuthenticationError, AuthorizationError
from core.security import decode_access_token
from db.session import get_db
from models.employee import AccountStatus, Employee, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Employee:
    """Resolve and validate the authenticated user strictly from the JWT token."""
    if credentials is None or credentials.scheme.lower() != 'bearer':
        raise AuthenticationError('Authentication credentials were not provided.')

    try:
        payload = decode_access_token(credentials.credentials)
    except InvalidTokenError as exc:
        raise AuthenticationError('Invalid or expired authentication token.') from exc

    user_id = str(payload.get('sub', ''))
    employee = db.scalar(select(Employee).where(Employee.id == user_id))
    if employee is None:
        raise AuthenticationError('Authenticated user account was not found.')

    if employee.account_status != AccountStatus.ACTIVE:
        raise AuthenticationError('Account is inactive.')

    return employee


def require_employee(
    current_user: Employee = Depends(get_current_user),
) -> Employee:
    """Allow access only to authenticated users with the Employee role."""
    if current_user.role != UserRole.EMPLOYEE:
        raise AuthorizationError('Employee role is required for this endpoint.')
    return current_user


def require_hr(
    current_user: Employee = Depends(get_current_user),
) -> Employee:
    """Allow access only to authenticated users with the HR role."""
    if current_user.role != UserRole.HR:
        raise AuthorizationError('HR authorization is required for this operation.')
    return current_user
