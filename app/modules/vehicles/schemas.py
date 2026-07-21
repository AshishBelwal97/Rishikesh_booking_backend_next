from datetime import date

from pydantic import BaseModel, Field

from app.modules.vehicles.models import FuelType, Transmission, VehicleStatus


class VehicleCategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    slug: str = Field(min_length=2, max_length=50, pattern=r"^[a-z0-9-]+$")
    description: str | None = None
    icon: str | None = None


class VehicleCategoryOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None
    icon: str | None
    is_active: bool


class VehicleCreate(BaseModel):
    category_id: str
    name: str = Field(min_length=2, max_length=100)
    brand: str
    model: str
    year: int = Field(ge=1990, le=2100)
    registration_number: str = Field(min_length=3, max_length=20)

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

    daily_price: float = Field(gt=0)
    weekly_price: float | None = Field(default=None, gt=0)
    monthly_price: float | None = Field(default=None, gt=0)
    security_deposit: float = Field(default=0, ge=0)

    city: str = "Rishikesh"
    location: str | None = None


class VehicleUpdate(BaseModel):
    category_id: str | None = None
    name: str | None = None
    brand: str | None = None
    model: str | None = None
    year: int | None = Field(default=None, ge=1990, le=2100)
    registration_number: str | None = None

    engine_cc: int | None = None
    mileage: float | None = None
    fuel_type: FuelType | None = None
    transmission: Transmission | None = None
    color: str | None = None

    current_km: int | None = None
    service_due_date: date | None = None
    insurance_expiry: date | None = None
    pollution_expiry: date | None = None
    helmet_included: bool | None = None

    images: list[str] | None = None
    description: str | None = None

    daily_price: float | None = Field(default=None, gt=0)
    weekly_price: float | None = Field(default=None, gt=0)
    monthly_price: float | None = Field(default=None, gt=0)
    security_deposit: float | None = Field(default=None, ge=0)

    city: str | None = None
    location: str | None = None


class VehicleStatusUpdate(BaseModel):
    status: VehicleStatus


class VehicleOut(BaseModel):
    id: str
    owner_id: str
    category_id: str
    name: str
    brand: str
    model: str
    year: int
    registration_number: str

    engine_cc: int | None
    mileage: float | None
    fuel_type: FuelType
    transmission: Transmission
    color: str | None

    current_km: int
    service_due_date: date | None
    insurance_expiry: date | None
    pollution_expiry: date | None
    helmet_included: bool

    images: list[str]
    description: str | None

    daily_price: float
    weekly_price: float | None
    monthly_price: float | None
    security_deposit: float

    city: str
    location: str | None

    status: VehicleStatus
    rating_avg: float
    rating_count: int
    is_active: bool


class PaginatedVehicles(BaseModel):
    items: list[VehicleOut]
    total: int
    page: int
    page_size: int
    total_pages: int
