import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from app.models.user import Role


class DepartmentBase(BaseModel):
    name: str = Field(..., max_length=100)


class DepartmentCreate(DepartmentBase):
    pass


class DepartmentRead(DepartmentBase):
    id: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── User ────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., max_length=200)
    password: str = Field(..., min_length=8)
    role: Role = Role.USER
    department_id: Optional[uuid.UUID] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, max_length=200)
    role: Optional[Role] = None
    department_id: Optional[uuid.UUID] = None
    is_active: Optional[bool] = None


class UserRead(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: Role
    department_id: Optional[uuid.UUID]
    is_active: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserReadWithDept(UserRead):
    department: Optional[DepartmentRead] = None


class TokenPayload(BaseModel):
    sub: str          # user id
    role: str
    exp: Optional[int] = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
