"""One-off dev seed: an admin user, the Scooty category, and sample vehicles.

Run with: .venv/Scripts/python -m scripts.seed
"""

import asyncio

from app.core.database import close_database_connection, connect_to_database
from app.core.security import hash_password
from app.modules.auth.models import User, UserRole
from app.modules.vehicles.models import FuelType, Transmission, Vehicle, VehicleCategory

ADMIN_EMAIL = "admin@rishikeshscooty.com"
ADMIN_PASSWORD = "Admin@12345"

SAMPLE_VEHICLES = [
    {
        "name": "Honda Activa 6G",
        "brand": "Honda",
        "model": "Activa 6G",
        "year": 2023,
        "registration_number": "UK07AB1001",
        "engine_cc": 110,
        "mileage": 45,
        "color": "Pearl White",
        "images": ["https://images.unsplash.com/photo-1554223789-df81106a45ed?w=800&q=80"],
        "description": "Reliable and fuel-efficient, perfect for city rides around Rishikesh.",
        "daily_price": 499,
        "weekly_price": 2999,
        "monthly_price": 9999,
        "security_deposit": 1500,
    },
    {
        "name": "TVS Jupiter",
        "brand": "TVS",
        "model": "Jupiter",
        "year": 2022,
        "registration_number": "UK07AB1002",
        "engine_cc": 110,
        "mileage": 42,
        "color": "Titanium Grey",
        "images": ["https://images.unsplash.com/photo-1597755269789-89407cf1a199?w=800&q=80"],
        "description": "Smooth ride with extra under-seat storage, great for longer trips.",
        "daily_price": 449,
        "weekly_price": 2699,
        "monthly_price": 8999,
        "security_deposit": 1500,
    },
    {
        "name": "Suzuki Access 125",
        "brand": "Suzuki",
        "model": "Access 125",
        "year": 2023,
        "registration_number": "UK07AB1003",
        "engine_cc": 125,
        "mileage": 40,
        "color": "Matte Black",
        "images": ["https://images.unsplash.com/photo-1565300480288-deb407e6ae15?w=800&q=80"],
        "description": "More power for the Rishikesh hills, ideal for two riders.",
        "daily_price": 599,
        "weekly_price": 3499,
        "monthly_price": 11999,
        "security_deposit": 2000,
    },
    {
        "name": "Ather 450X",
        "brand": "Ather",
        "model": "450X",
        "year": 2024,
        "registration_number": "UK07AB1004",
        "engine_cc": None,
        "fuel_type": FuelType.ELECTRIC,
        "mileage": None,
        "color": "Mint Green",
        "images": ["https://images.unsplash.com/photo-1503434396599-58ba8a18d932?w=800&q=80"],
        "description": "Zero-emission electric scooty with smart connected features.",
        "daily_price": 699,
        "weekly_price": 3999,
        "monthly_price": 13999,
        "security_deposit": 2500,
    },
]


async def seed():
    await connect_to_database()

    admin = await User.find_one(User.email == ADMIN_EMAIL)
    if not admin:
        admin = User(
            name="Platform Admin",
            email=ADMIN_EMAIL,
            phone="9999999999",
            hashed_password=hash_password(ADMIN_PASSWORD),
            role=UserRole.SUPER_ADMIN,
            is_verified=True,
        )
        await admin.insert()
        print(f"Created admin user: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
    else:
        print("Admin user already exists, skipping")

    category = await VehicleCategory.find_one(VehicleCategory.slug == "scooty")
    if not category:
        category = VehicleCategory(name="Scooty", slug="scooty", description="Automatic scooties")
        await category.insert()
        print("Created 'scooty' category")
    else:
        print("'scooty' category already exists, skipping")

    created = 0
    for data in SAMPLE_VEHICLES:
        exists = await Vehicle.find_one(Vehicle.registration_number == data["registration_number"])
        if exists:
            continue
        vehicle = Vehicle(
            owner_id=admin.id,
            category_id=category.id,
            transmission=Transmission.AUTOMATIC,
            **data,
        )
        await vehicle.insert()
        created += 1

    print(f"Created {created} sample vehicles ({len(SAMPLE_VEHICLES) - created} already existed)")

    await close_database_connection()


if __name__ == "__main__":
    asyncio.run(seed())
