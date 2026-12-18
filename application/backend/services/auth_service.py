from sqlalchemy import select
from sqlalchemy.orm import Session

from core.exceptions import AuthenticationError
from core.security import create_access_token, verify_password
from models.employee import AccountStatus, Employee
from schemas.auth import AuthUserResponse, LoginResponse


def to_auth_user_response(employee: Employee) -> AuthUserResponse:
    return AuthUserResponse(
        id=employee.id,
        employee_code=employee.employee_code,
        name=employee.full_name,
        email=employee.email,
        role=employee.role,
        title=employee.title,
        department=employee.department,
    )


def authenticate_user(db: Session, email: str, password: str) -> LoginResponse:
    normalized_email = email.strip().lower()
    employee = db.scalar(
        select(Employee).where(Employee.email == normalized_email)
    )

    if employee is None or not verify_password(password, employee.password_hash):
        raise AuthenticationError('Invalid email or password.')

    if employee.account_status != AccountStatus.ACTIVE:
        raise AuthenticationError('This account is inactive. Contact HR administration.')

    token = create_access_token(subject=employee.id, role=employee.role.value)
    return LoginResponse(
        access_token=token,
        token_type='bearer',
        user=to_auth_user_response(employee),
    )
