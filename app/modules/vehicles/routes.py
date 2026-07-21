from fastapi import APIRouter, Depends, Query, status

from app.common.deps import require_roles
from app.modules.auth.models import User, UserRole
from app.modules.vehicles.models import FuelType, Transmission, VehicleStatus
from app.modules.vehicles.schemas import (
    PaginatedVehicles,
    VehicleCategoryCreate,
    VehicleCategoryOut,
    VehicleCreate,
    VehicleOut,
    VehicleStatusUpdate,
    VehicleUpdate,
)
from app.modules.vehicles.service import (
    create_category,
    create_vehicle,
    delete_vehicle,
    get_vehicle,
    list_categories,
    list_vehicles,
    permanently_delete_vehicle,
    restore_vehicle,
    update_vehicle,
    update_vehicle_status,
)

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])

manage_vehicles = require_roles(UserRole.ADMIN, UserRole.SUPER_ADMIN, UserRole.VENDOR)


@router.get("/categories", response_model=list[VehicleCategoryOut])
async def get_categories():
    return await list_categories(active_only=True)


@router.post(
    "/categories",
    response_model=VehicleCategoryOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(manage_vehicles)],
)
async def add_category(payload: VehicleCategoryCreate):
    return await create_category(payload)


@router.get("/manage", response_model=PaginatedVehicles, dependencies=[Depends(manage_vehicles)])
async def get_vehicles_for_management(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: VehicleStatus | None = Query(None, alias="status"),
    search: str | None = None,
):
    return await list_vehicles(
        page=page,
        page_size=page_size,
        search=search,
        status_filter=status_filter,
        include_inactive=True,
    )


@router.get("", response_model=PaginatedVehicles)
async def get_vehicles(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
    category: str | None = None,
    city: str | None = None,
    fuel_type: FuelType | None = None,
    transmission: Transmission | None = None,
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    search: str | None = None,
):
    return await list_vehicles(
        page=page,
        page_size=page_size,
        category_slug=category,
        city=city,
        fuel_type=fuel_type,
        transmission=transmission,
        min_price=min_price,
        max_price=max_price,
        search=search,
        status_filter=VehicleStatus.AVAILABLE,
    )


@router.get("/{vehicle_id}", response_model=VehicleOut)
async def get_vehicle_detail(vehicle_id: str):
    return await get_vehicle(vehicle_id)


@router.post("", response_model=VehicleOut, status_code=status.HTTP_201_CREATED)
async def add_vehicle(payload: VehicleCreate, current_user: User = Depends(manage_vehicles)):
    return await create_vehicle(payload, owner_id=current_user.id)


@router.put("/{vehicle_id}", response_model=VehicleOut, dependencies=[Depends(manage_vehicles)])
async def edit_vehicle(vehicle_id: str, payload: VehicleUpdate):
    return await update_vehicle(vehicle_id, payload)


@router.patch(
    "/{vehicle_id}/status", response_model=VehicleOut, dependencies=[Depends(manage_vehicles)]
)
async def change_vehicle_status(vehicle_id: str, payload: VehicleStatusUpdate):
    return await update_vehicle_status(vehicle_id, payload.status)


@router.delete(
    "/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(manage_vehicles)]
)
async def remove_vehicle(vehicle_id: str):
    await delete_vehicle(vehicle_id)


@router.post(
    "/{vehicle_id}/restore", response_model=VehicleOut, dependencies=[Depends(manage_vehicles)]
)
async def restore_vehicle_route(vehicle_id: str):
    return await restore_vehicle(vehicle_id)


@router.delete(
    "/{vehicle_id}/permanent",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(manage_vehicles)],
)
async def remove_vehicle_permanently(vehicle_id: str):
    await permanently_delete_vehicle(vehicle_id)
