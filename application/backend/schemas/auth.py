from pydantic import EmailStr, Field

from models.employee import UserRole
from schemas.common import CamelModel


class LoginRequest(CamelModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class AuthUserResponse(CamelModel):
    id: str
    employee_code: str
    name: str
    email: EmailStr
    role: UserRole
    title: str
    department: str


class LoginResponse(CamelModel):
    access_token: str
    token_type: str = 'bearer'
    user: AuthUserResponse
