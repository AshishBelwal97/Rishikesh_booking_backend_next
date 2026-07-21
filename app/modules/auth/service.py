from datetime import datetime, timezone

from fastapi import HTTPException, status

from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)


def _to_user_out(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        name=user.name,
        email=user.email,
        phone=user.phone,
        role=user.role,
        is_active=user.is_active,
        is_verified=user.is_verified,
        address=user.address,
        emergency_contact_name=user.emergency_contact_name,
        emergency_contact_phone=user.emergency_contact_phone,
        profile_image_url=user.profile_image_url,
        created_at=user.created_at,
    )


def _issue_tokens(user: User) -> TokenResponse:
    user_id = str(user.id)
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
        user=_to_user_out(user),
    )


async def register_user(payload: RegisterRequest) -> TokenResponse:
    if await User.find_one(User.email == payload.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email is already registered")
    if await User.find_one(User.phone == payload.phone):
        raise HTTPException(status.HTTP_409_CONFLICT, "Phone number is already registered")

    user = User(
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
    )
    await user.insert()

    return _issue_tokens(user)


async def authenticate_user(payload: LoginRequest) -> TokenResponse:
    user = await User.find_one(User.email == payload.email)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is deactivated")

    return _issue_tokens(user)


async def refresh_access_token(user: User) -> TokenResponse:
    return _issue_tokens(user)


def serialize_user(user: User) -> UserOut:
    return _to_user_out(user)


async def update_profile(user: User, payload: ProfileUpdateRequest) -> UserOut:
    updates = payload.model_dump(exclude_unset=True)

    if "phone" in updates and updates["phone"] != user.phone:
        existing = await User.find_one(User.phone == updates["phone"])
        if existing:
            raise HTTPException(status.HTTP_409_CONFLICT, "Phone number is already in use")

    for field, value in updates.items():
        setattr(user, field, value)

    user.updated_at = datetime.now(timezone.utc)
    await user.save()
    return _to_user_out(user)
