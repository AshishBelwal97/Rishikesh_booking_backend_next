import math
import re
from datetime import datetime, timezone

from beanie import PydanticObjectId
from beanie.operators import GTE, LTE, RegEx
from fastapi import HTTPException, status

from app.modules.vehicles.models import FuelType, Transmission, Vehicle, VehicleCategory, VehicleStatus
from app.modules.vehicles.schemas import (
    PaginatedVehicles,
    VehicleCategoryCreate,
    VehicleCategoryOut,
    VehicleCreate,
    VehicleOut,
    VehicleUpdate,
)


def _to_category_out(category: VehicleCategory) -> VehicleCategoryOut:
    return VehicleCategoryOut(
        id=str(category.id),
        name=category.name,
        slug=category.slug,
        description=category.description,
        icon=category.icon,
        is_active=category.is_active,
    )


def _to_vehicle_out(vehicle: Vehicle) -> VehicleOut:
    return VehicleOut(
        id=str(vehicle.id),
        owner_id=str(vehicle.owner_id),
        category_id=str(vehicle.category_id),
        name=vehicle.name,
        brand=vehicle.brand,
        model=vehicle.model,
        year=vehicle.year,
        registration_number=vehicle.registration_number,
        engine_cc=vehicle.engine_cc,
        mileage=vehicle.mileage,
        fuel_type=vehicle.fuel_type,
        transmission=vehicle.transmission,
        color=vehicle.color,
        current_km=vehicle.current_km,
        service_due_date=vehicle.service_due_date,
        insurance_expiry=vehicle.insurance_expiry,
        pollution_expiry=vehicle.pollution_expiry,
        helmet_included=vehicle.helmet_included,
        images=vehicle.images,
        description=vehicle.description,
        daily_price=vehicle.daily_price,
        weekly_price=vehicle.weekly_price,
        monthly_price=vehicle.monthly_price,
        security_deposit=vehicle.security_deposit,
        city=vehicle.city,
        location=vehicle.location,
        status=vehicle.status,
        rating_avg=vehicle.rating_avg,
        rating_count=vehicle.rating_count,
        is_active=vehicle.is_active,
    )


async def get_category_or_404(category_id: str) -> VehicleCategory:
    try:
        oid = PydanticObjectId(category_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid category id")

    category = await VehicleCategory.get(oid)
    if not category:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    return category


async def create_category(payload: VehicleCategoryCreate) -> VehicleCategoryOut:
    if await VehicleCategory.find_one(VehicleCategory.slug == payload.slug):
        raise HTTPException(status.HTTP_409_CONFLICT, "Category slug already exists")

    category = VehicleCategory(**payload.model_dump())
    await category.insert()
    return _to_category_out(category)


async def list_categories(active_only: bool = True) -> list[VehicleCategoryOut]:
    query = VehicleCategory.find(VehicleCategory.is_active == True) if active_only else VehicleCategory.find()
    categories = await query.sort("name").to_list()
    return [_to_category_out(c) for c in categories]


async def get_vehicle_or_404(vehicle_id: str) -> Vehicle:
    try:
        oid = PydanticObjectId(vehicle_id)
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid vehicle id")

    vehicle = await Vehicle.get(oid)
    if not vehicle:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehicle not found")
    return vehicle


async def get_vehicle(vehicle_id: str) -> VehicleOut:
    vehicle = await get_vehicle_or_404(vehicle_id)
    return _to_vehicle_out(vehicle)


async def create_vehicle(payload: VehicleCreate, owner_id: PydanticObjectId) -> VehicleOut:
    category = await get_category_or_404(payload.category_id)

    if await Vehicle.find_one(Vehicle.registration_number == payload.registration_number):
        raise HTTPException(status.HTTP_409_CONFLICT, "Registration number already exists")

    data = payload.model_dump(exclude={"category_id"})
    vehicle = Vehicle(owner_id=owner_id, category_id=category.id, **data)
    await vehicle.insert()
    return _to_vehicle_out(vehicle)


async def update_vehicle(vehicle_id: str, payload: VehicleUpdate) -> VehicleOut:
    vehicle = await get_vehicle_or_404(vehicle_id)
    updates = payload.model_dump(exclude_unset=True)

    if "category_id" in updates:
        category = await get_category_or_404(updates.pop("category_id"))
        vehicle.category_id = category.id

    if "registration_number" in updates and updates["registration_number"] != vehicle.registration_number:
        existing = await Vehicle.find_one(Vehicle.registration_number == updates["registration_number"])
        if existing:
            raise HTTPException(status.HTTP_409_CONFLICT, "Registration number already exists")

    for field, value in updates.items():
        setattr(vehicle, field, value)

    vehicle.updated_at = datetime.now(timezone.utc)
    await vehicle.save()
    return _to_vehicle_out(vehicle)


async def update_vehicle_status(vehicle_id: str, new_status: VehicleStatus) -> VehicleOut:
    vehicle = await get_vehicle_or_404(vehicle_id)
    vehicle.status = new_status
    await vehicle.save()
    return _to_vehicle_out(vehicle)


async def delete_vehicle(vehicle_id: str) -> None:
    vehicle = await get_vehicle_or_404(vehicle_id)
    vehicle.is_active = False
    vehicle.status = VehicleStatus.INACTIVE
    await vehicle.save()


async def restore_vehicle(vehicle_id: str) -> VehicleOut:
    vehicle = await get_vehicle_or_404(vehicle_id)
    vehicle.is_active = True
    await vehicle.save()
    return _to_vehicle_out(vehicle)


async def permanently_delete_vehicle(vehicle_id: str) -> None:
    from app.modules.bookings.models import Booking

    vehicle = await get_vehicle_or_404(vehicle_id)

    has_bookings = await Booking.find_one(Booking.vehicle_id == vehicle.id)
    if has_bookings:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This vehicle has booking history and cannot be permanently deleted. Deactivate it instead.",
        )

    await vehicle.delete()


async def list_vehicles(
    *,
    page: int = 1,
    page_size: int = 12,
    category_slug: str | None = None,
    city: str | None = None,
    fuel_type: FuelType | None = None,
    transmission: Transmission | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    search: str | None = None,
    status_filter: VehicleStatus | None = None,
    include_inactive: bool = False,
) -> PaginatedVehicles:
    conditions = []

    if not include_inactive:
        conditions.append(Vehicle.is_active == True)

    if status_filter:
        conditions.append(Vehicle.status == status_filter)

    if category_slug:
        category = await VehicleCategory.find_one(VehicleCategory.slug == category_slug)
        if not category:
            return PaginatedVehicles(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        conditions.append(Vehicle.category_id == category.id)

    if city:
        conditions.append(RegEx(Vehicle.city, f"^{re.escape(city)}$", "i"))

    if fuel_type:
        conditions.append(Vehicle.fuel_type == fuel_type)

    if transmission:
        conditions.append(Vehicle.transmission == transmission)

    if min_price is not None:
        conditions.append(GTE(Vehicle.daily_price, min_price))

    if max_price is not None:
        conditions.append(LTE(Vehicle.daily_price, max_price))

    if search:
        conditions.append(RegEx(Vehicle.name, re.escape(search), "i"))

    query = Vehicle.find(*conditions) if conditions else Vehicle.find()

    total = await query.count()
    total_pages = math.ceil(total / page_size) if total else 0

    vehicles = (
        await query.sort("-created_at")
        .skip((page - 1) * page_size)
        .limit(page_size)
        .to_list()
    )

    return PaginatedVehicles(
        items=[_to_vehicle_out(v) for v in vehicles],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
