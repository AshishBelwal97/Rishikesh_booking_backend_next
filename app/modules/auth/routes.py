from fastapi import APIRouter, Depends, status

from app.common.deps import get_current_user, get_user_from_refresh_token
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    LoginRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.modules.auth.service import (
    authenticate_user,
    refresh_access_token,
    register_user,
    serialize_user,
    update_profile,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest):
    return await register_user(payload)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest):
    return await authenticate_user(payload)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest):
    user = await get_user_from_refresh_token(payload.refresh_token)
    return await refresh_access_token(user)


@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.patch("/me", response_model=UserOut)
async def update_me(
    payload: ProfileUpdateRequest, current_user: User = Depends(get_current_user)
):
    return await update_profile(current_user, payload)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(current_user: User = Depends(get_current_user)):
    return None
