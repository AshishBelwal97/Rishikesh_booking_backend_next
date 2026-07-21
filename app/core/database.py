from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings
from app.modules.auth.models import User
from app.modules.bookings.models import Booking
from app.modules.vehicles.models import Vehicle, VehicleCategory

_client: AsyncIOMotorClient | None = None


async def connect_to_database() -> None:
    global _client
    _client = AsyncIOMotorClient(settings.mongo_uri)
    await init_beanie(
        database=_client[settings.mongo_db_name],
        document_models=[User, VehicleCategory, Vehicle, Booking],
    )


async def close_database_connection() -> None:
    if _client is not None:
        _client.close()
