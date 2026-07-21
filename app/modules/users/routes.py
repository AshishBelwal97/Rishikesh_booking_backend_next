from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.common.deps import require_roles
from app.modules.auth.models import User, UserRole
from app.modules.auth.schemas import UserOut
from app.modules.auth.service import serialize_user

router = APIRouter(prefix="/users", tags=["Users"])

view_users = require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.VENDOR)


@router.get("/{user_id}", response_model=UserOut, dependencies=[Depends(view_users)])
async def get_user(user_id: str):
    try:
        oid = PydanticObjectId(user_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid user id")

    user = await User.get(oid)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    return serialize_user(user)
