from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.modules.bookings.models import BookingStatus, PaymentStatus


class BookingCreate(BaseModel):
    vehicle_id: str
    pickup_datetime: datetime
    return_datetime: datetime
    license_number: str = Field(min_length=4, max_length=20)
    license_image_url: str
    accept_terms: bool

    @field_validator("accept_terms")
    @classmethod
    def must_accept_terms(cls, value: bool) -> bool:
        if not value:
            raise ValueError("You must accept the terms and conditions")
        return value

    @field_validator("return_datetime")
    @classmethod
    def return_after_pickup(cls, value: datetime, info):
        pickup = info.data.get("pickup_datetime")
        if pickup and value <= pickup:
            raise ValueError("Return date must be after pickup date")
        return value


class BookingStatusUpdate(BaseModel):
    status: BookingStatus
    admin_notes: str | None = None


class BookingCancelRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


class AvailabilityQuery(BaseModel):
    pickup_datetime: datetime
    return_datetime: datetime


class AvailabilityOut(BaseModel):
    available: bool


class BookingOut(BaseModel):
    id: str
    customer_id: str
    vehicle_id: str
    owner_id: str

    pickup_datetime: datetime
    return_datetime: datetime

    license_number: str
    license_image_url: str

    daily_price: float
    total_days: int
    subtotal: float
    security_deposit: float
    advance_amount: float

    actual_return_datetime: datetime | None
    late_hours: int
    late_fee: float

    status: BookingStatus
    payment_status: PaymentStatus

    cancellation_reason: str | None
    admin_notes: str | None
    created_at: datetime


class PaginatedBookings(BaseModel):
    items: list[BookingOut]
    total: int
    page: int
    page_size: int
    total_pages: int
