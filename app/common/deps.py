from beanie import PydanticObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_token
from app.modules.auth.models import User, UserRole

bearer_scheme = HTTPBearer()


async def _get_user_from_token(token: str, expected_type: str) -> User:
    payload = decode_token(token)
    if not payload or payload.get("type") != expected_type:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    try:
        user_id = PydanticObjectId(payload["sub"])
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token subject")

    user = await User.get(user_id)
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")

    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> User:
    return await _get_user_from_token(credentials.credentials, expected_type="access")


async def get_user_from_refresh_token(refresh_token: str) -> User:
    return await _get_user_from_token(refresh_token, expected_type="refresh")


def require_roles(*roles: UserRole):
    async def _dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user

    return _dependency
