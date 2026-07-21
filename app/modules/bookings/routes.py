from datetime import datetime

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, Query, status

from app.common.deps import get_current_user, require_roles
from app.modules.auth.models import User, UserRole
from app.modules.bookings.models import BookingStatus
from app.modules.bookings.schemas import (
    AvailabilityOut,
    BookingCancelRequest,
    BookingCreate,
    BookingOut,
    BookingStatusUpdate,
    PaginatedBookings,
)
from app.modules.bookings.service import (
    cancel_booking,
    create_booking,
    get_booking,
    is_vehicle_available,
    list_all_bookings,
    list_my_bookings,
    update_booking_status,
)

router = APIRouter(prefix="/bookings", tags=["Bookings"])

manage_bookings = require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.VENDOR)
customer_only = require_roles(UserRole.CUSTOMER)


@router.get("/availability", response_model=AvailabilityOut)
async def check_availability(
    vehicle_id: str,
    pickup_datetime: datetime,
    return_datetime: datetime,
):
    available = await is_vehicle_available(
        PydanticObjectId(vehicle_id), pickup_datetime, return_datetime
    )
    return AvailabilityOut(available=available)


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
async def add_booking(payload: BookingCreate, current_user: User = Depends(customer_only)):
    return await create_booking(payload, current_user)


@router.get("/me", response_model=PaginatedBookings)
async def my_bookings(
    status_filter: BookingStatus | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
):
    return await list_my_bookings(current_user.id, status_filter, page, page_size)


@router.get("", response_model=PaginatedBookings, dependencies=[Depends(manage_bookings)])
async def all_bookings(
    status_filter: BookingStatus | None = Query(None, alias="status"),
    vehicle_id: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
):
    return await list_all_bookings(status_filter, vehicle_id, page, page_size)


@router.get("/{booking_id}", response_model=BookingOut)
async def get_booking_detail(booking_id: str, current_user: User = Depends(get_current_user)):
    return await get_booking(booking_id, current_user)


@router.post("/{booking_id}/cancel", response_model=BookingOut)
async def cancel_my_booking(
    booking_id: str,
    payload: BookingCancelRequest,
    current_user: User = Depends(get_current_user),
):
    return await cancel_booking(booking_id, current_user, payload.reason)


@router.patch(
    "/{booking_id}/status", response_model=BookingOut, dependencies=[Depends(manage_bookings)]
)
async def change_booking_status(booking_id: str, payload: BookingStatusUpdate):
    return await update_booking_status(booking_id, payload.status, payload.admin_notes)
