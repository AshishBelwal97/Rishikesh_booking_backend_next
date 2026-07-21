import math
from datetime import datetime, timezone

from beanie import PydanticObjectId
from beanie.operators import In
from fastapi import HTTPException, status

from app.core.config import settings
from app.modules.auth.models import User, UserRole
from app.modules.bookings.models import ACTIVE_BOOKING_STATUSES, Booking, BookingStatus, PaymentStatus
from app.modules.bookings.schemas import BookingCreate, BookingOut, PaginatedBookings
from app.modules.notifications.service import format_new_booking_message, send_whatsapp_to_admin
from app.modules.vehicles.models import Vehicle, VehicleStatus
from app.modules.vehicles.service import get_vehicle_or_404

ALLOWED_TRANSITIONS = {
    BookingStatus.PENDING: {BookingStatus.CONFIRMED, BookingStatus.REJECTED, BookingStatus.CANCELLED},
    BookingStatus.CONFIRMED: {BookingStatus.RUNNING, BookingStatus.CANCELLED},
    BookingStatus.RUNNING: {BookingStatus.COMPLETED},
    BookingStatus.COMPLETED: set(),
    BookingStatus.CANCELLED: set(),
    BookingStatus.REJECTED: set(),
}


def _to_booking_out(booking: Booking) -> BookingOut:
    return BookingOut(
        id=str(booking.id),
        customer_id=str(booking.customer_id),
        vehicle_id=str(booking.vehicle_id),
        owner_id=str(booking.owner_id),
        pickup_datetime=booking.pickup_datetime,
        return_datetime=booking.return_datetime,
        license_number=booking.license_number,
        license_image_url=booking.license_image_url,
        daily_price=booking.daily_price,
        total_days=booking.total_days,
        subtotal=booking.subtotal,
        security_deposit=booking.security_deposit,
        advance_amount=booking.advance_amount,
        actual_return_datetime=booking.actual_return_datetime,
        late_hours=booking.late_hours,
        late_fee=booking.late_fee,
        status=booking.status,
        payment_status=booking.payment_status,
        cancellation_reason=booking.cancellation_reason,
        admin_notes=booking.admin_notes,
        created_at=booking.created_at,
    )


async def is_vehicle_available(
    vehicle_id: PydanticObjectId,
    pickup_datetime: datetime,
    return_datetime: datetime,
    exclude_booking_id: PydanticObjectId | None = None,
) -> bool:
    conditions = [
        Booking.vehicle_id == vehicle_id,
        In(Booking.status, ACTIVE_BOOKING_STATUSES),
        Booking.pickup_datetime < return_datetime,
        Booking.return_datetime > pickup_datetime,
    ]
    if exclude_booking_id:
        conditions.append(Booking.id != exclude_booking_id)

    overlapping = await Booking.find(*conditions).count()
    return overlapping == 0


def _calculate_pricing(daily_price: float, pickup: datetime, return_dt: datetime) -> dict:
    total_hours = (return_dt - pickup).total_seconds() / 3600
    total_days = max(1, math.ceil(total_hours / 24))
    subtotal = round(daily_price * total_days, 2)
    advance_amount = round(subtotal * settings.advance_payment_percentage, 2)
    return {"total_days": total_days, "subtotal": subtotal, "advance_amount": advance_amount}


def _calculate_late_fee(scheduled_return: datetime, actual_return: datetime) -> dict:
    if scheduled_return.tzinfo is None:
        scheduled_return = scheduled_return.replace(tzinfo=timezone.utc)
    if actual_return.tzinfo is None:
        actual_return = actual_return.replace(tzinfo=timezone.utc)

    if actual_return <= scheduled_return:
        return {"late_hours": 0, "late_fee": 0.0}

    late_seconds = (actual_return - scheduled_return).total_seconds()
    late_hours = math.ceil(late_seconds / 3600)
    late_fee = round(late_hours * settings.late_fee_per_hour, 2)
    return {"late_hours": late_hours, "late_fee": late_fee}


async def create_booking(payload: BookingCreate, customer: User) -> BookingOut:
    try:
        vehicle_oid = PydanticObjectId(payload.vehicle_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid vehicle id")

    vehicle = await get_vehicle_or_404(payload.vehicle_id)
    if not vehicle.is_active or vehicle.status == VehicleStatus.INACTIVE:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "This vehicle is not available for booking")

    now = datetime.now(timezone.utc)
    pickup = payload.pickup_datetime
    if pickup.tzinfo is None:
        pickup = pickup.replace(tzinfo=timezone.utc)
    return_dt = payload.return_datetime
    if return_dt.tzinfo is None:
        return_dt = return_dt.replace(tzinfo=timezone.utc)

    if pickup < now:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Pickup date cannot be in the past")

    available = await is_vehicle_available(vehicle_oid, pickup, return_dt)
    if not available:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This vehicle is already booked for the selected dates"
        )

    pricing = _calculate_pricing(vehicle.daily_price, pickup, return_dt)

    booking = Booking(
        customer_id=customer.id,
        vehicle_id=vehicle_oid,
        owner_id=vehicle.owner_id,
        pickup_datetime=pickup,
        return_datetime=return_dt,
        license_number=payload.license_number,
        license_image_url=payload.license_image_url,
        daily_price=vehicle.daily_price,
        security_deposit=vehicle.security_deposit,
        **pricing,
    )
    await booking.insert()

    await send_whatsapp_to_admin(
        format_new_booking_message(
            customer_name=customer.name,
            customer_phone=customer.phone,
            vehicle_name=vehicle.name,
            pickup=pickup.strftime("%d %b %Y, %I:%M %p"),
            return_=return_dt.strftime("%d %b %Y, %I:%M %p"),
            subtotal=pricing["subtotal"],
        )
    )

    return _to_booking_out(booking)


async def get_booking_or_404(booking_id: str) -> Booking:
    try:
        oid = PydanticObjectId(booking_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid booking id")

    booking = await Booking.get(oid)
    if not booking:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return booking


def ensure_can_view_booking(booking: Booking, user: User) -> None:
    is_owner = booking.customer_id == user.id
    is_staff = user.role in {UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.VENDOR}
    if not is_owner and not is_staff:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot view this booking")


async def get_booking(booking_id: str, user: User) -> BookingOut:
    booking = await get_booking_or_404(booking_id)
    ensure_can_view_booking(booking, user)
    return _to_booking_out(booking)


async def list_my_bookings(
    customer_id: PydanticObjectId,
    status_filter: BookingStatus | None,
    page: int,
    page_size: int,
) -> PaginatedBookings:
    conditions = [Booking.customer_id == customer_id]
    if status_filter:
        conditions.append(Booking.status == status_filter)

    query = Booking.find(*conditions)
    total = await query.count()
    total_pages = math.ceil(total / page_size) if total else 0

    bookings = (
        await query.sort("-created_at").skip((page - 1) * page_size).limit(page_size).to_list()
    )
    return PaginatedBookings(
        items=[_to_booking_out(b) for b in bookings],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def list_all_bookings(
    status_filter: BookingStatus | None,
    vehicle_id: str | None,
    page: int,
    page_size: int,
) -> PaginatedBookings:
    conditions = []
    if status_filter:
        conditions.append(Booking.status == status_filter)
    if vehicle_id:
        try:
            conditions.append(Booking.vehicle_id == PydanticObjectId(vehicle_id))
        except Exception:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid vehicle id")

    query = Booking.find(*conditions) if conditions else Booking.find()
    total = await query.count()
    total_pages = math.ceil(total / page_size) if total else 0

    bookings = (
        await query.sort("-created_at").skip((page - 1) * page_size).limit(page_size).to_list()
    )
    return PaginatedBookings(
        items=[_to_booking_out(b) for b in bookings],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def update_booking_status(
    booking_id: str, new_status: BookingStatus, admin_notes: str | None
) -> BookingOut:
    booking = await get_booking_or_404(booking_id)

    allowed = ALLOWED_TRANSITIONS.get(booking.status, set())
    if new_status not in allowed:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Cannot move booking from '{booking.status.value}' to '{new_status.value}'",
        )

    booking.status = new_status
    if admin_notes:
        booking.admin_notes = admin_notes
    if new_status == BookingStatus.RUNNING:
        vehicle = await Vehicle.get(booking.vehicle_id)
        if vehicle:
            vehicle.status = VehicleStatus.BOOKED
            await vehicle.save()
    if new_status == BookingStatus.COMPLETED:
        actual_return = datetime.now(timezone.utc)
        booking.actual_return_datetime = actual_return
        late = _calculate_late_fee(booking.return_datetime, actual_return)
        booking.late_hours = late["late_hours"]
        booking.late_fee = late["late_fee"]

        vehicle = await Vehicle.get(booking.vehicle_id)
        if vehicle:
            vehicle.status = VehicleStatus.AVAILABLE
            await vehicle.save()

    booking.updated_at = datetime.now(timezone.utc)
    await booking.save()
    return _to_booking_out(booking)


async def cancel_booking(booking_id: str, user: User, reason: str) -> BookingOut:
    booking = await get_booking_or_404(booking_id)
    ensure_can_view_booking(booking, user)

    is_staff = user.role in {UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.VENDOR}
    if not is_staff and booking.customer_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You cannot cancel this booking")

    if booking.status not in {BookingStatus.PENDING, BookingStatus.CONFIRMED}:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Booking in '{booking.status.value}' status cannot be cancelled",
        )

    booking.status = BookingStatus.CANCELLED
    booking.cancellation_reason = reason
    booking.updated_at = datetime.now(timezone.utc)
    await booking.save()
    return _to_booking_out(booking)
