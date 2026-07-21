from datetime import datetime, timezone
from enum import Enum

from beanie import Document, Indexed, PydanticObjectId
from pydantic import Field
from typing import Annotated


class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    RUNNING = "running"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


ACTIVE_BOOKING_STATUSES = [BookingStatus.PENDING, BookingStatus.CONFIRMED, BookingStatus.RUNNING]


class Booking(Document):
    customer_id: Annotated[PydanticObjectId, Indexed()]
    vehicle_id: Annotated[PydanticObjectId, Indexed()]
    owner_id: Annotated[PydanticObjectId, Indexed()]

    pickup_datetime: datetime
    return_datetime: datetime

    license_number: str
    license_image_url: str

    daily_price: float
    total_days: int
    subtotal: float
    security_deposit: float
    advance_amount: float

    actual_return_datetime: datetime | None = None
    late_hours: int = 0
    late_fee: float = 0

    status: BookingStatus = BookingStatus.PENDING
    payment_status: PaymentStatus = PaymentStatus.PENDING

    cancellation_reason: str | None = None
    admin_notes: str | None = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "bookings"
