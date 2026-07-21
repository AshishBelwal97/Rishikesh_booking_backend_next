from datetime import date, datetime, timezone
from enum import Enum

from beanie import Document, Indexed, PydanticObjectId
from pydantic import Field
from typing import Annotated


class FuelType(str, Enum):
    PETROL = "petrol"
    ELECTRIC = "electric"
    HYBRID = "hybrid"


class Transmission(str, Enum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"


class VehicleStatus(str, Enum):
    AVAILABLE = "available"
    BOOKED = "booked"
    MAINTENANCE = "maintenance"
    INACTIVE = "inactive"


class VehicleCategory(Document):
    name: str
    slug: Annotated[str, Indexed(unique=True)]
    description: str | None = None
    icon: str | None = None
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "vehicle_categories"


class Vehicle(Document):
    owner_id: Annotated[PydanticObjectId, Indexed()]
    category_id: Annotated[PydanticObjectId, Indexed()]

    name: str
    brand: str
    model: str
    year: int
    registration_number: Annotated[str, Indexed(unique=True)]

    engine_cc: int | None = None
    mileage: float | None = None
    fuel_type: FuelType = FuelType.PETROL
    transmission: Transmission = Transmission.AUTOMATIC
    color: str | None = None

    current_km: int = 0
    service_due_date: date | None = None
    insurance_expiry: date | None = None
    pollution_expiry: date | None = None
    helmet_included: bool = True

    images: list[str] = Field(default_factory=list)
    description: str | None = None

    daily_price: float
    weekly_price: float | None = None
    monthly_price: float | None = None
    security_deposit: float = 0

    city: str = "Rishikesh"
    location: str | None = None

    status: VehicleStatus = VehicleStatus.AVAILABLE
    rating_avg: float = 0
    rating_count: int = 0
    is_active: bool = True

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    class Settings:
        name = "vehicles"
