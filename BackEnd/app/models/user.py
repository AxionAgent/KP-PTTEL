from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    fullName: str
    email: EmailStr
    password: str
    department: str
    employeeId: str
    phone: str


class UpdateUserRequest(BaseModel):
    fullName: Optional[str] = None
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    employeeId: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[Literal["superuser", "admin", "user"]] = None
    password: Optional[str] = None


class PublicUser(BaseModel):
    id: int
    name: str
    email: str
    employeeId: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    role: Literal["superuser", "admin", "user"]
    status: Literal["pending", "approved"] = "approved"
    adminRequestStatus: Optional[Literal["pending", "approved", "declined"]] = None


class PendingRegisterResponse(BaseModel):
    pending: bool = True
    message: str


class MeResponse(BaseModel):
    user: PublicUser
