import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.modules.auth.models import UserRole

PHONE_REGEX = re.compile(r"^[6-9]\d{9}$")


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str
    password: str = Field(min_length=8, max_length=72)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not PHONE_REGEX.match(value):
            raise ValueError("Enter a valid 10-digit Indian mobile number")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class RefreshRequest(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    phone: str
    role: UserRole
    is_active: bool
    is_verified: bool
    address: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    profile_image_url: str | None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = None
    address: str | None = Field(default=None, max_length=300)
    emergency_contact_name: str | None = Field(default=None, max_length=100)
    emergency_contact_phone: str | None = None
    profile_image_url: str | None = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is not None and not PHONE_REGEX.match(value):
            raise ValueError("Enter a valid 10-digit Indian mobile number")
        return value

    @field_validator("emergency_contact_phone")
    @classmethod
    def validate_emergency_phone(cls, value: str | None) -> str | None:
        if value is not None and value != "" and not PHONE_REGEX.match(value):
            raise ValueError("Enter a valid 10-digit Indian mobile number")
        return value
