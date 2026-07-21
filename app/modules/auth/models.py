from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed
from pydantic import EmailStr, Field
from typing import Annotated


class UserRole(str, Enum):
    CUSTOMER = "customer"
    VENDOR = "vendor"
    STAFF = "staff"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class User(Document):
    name: str
    email: Annotated[EmailStr, Indexed(unique=True)]
    phone: Annotated[str, Indexed(unique=True)]
    hashed_password: str
    role: UserRole = UserRole.CUSTOMER
    is_active: bool = True
    is_verified: bool = False

    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    profile_image_url: str | None = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "users"
