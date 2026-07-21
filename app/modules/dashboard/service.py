from datetime import datetime, time, timezone

from beanie.operators import In

from app.modules.auth.models import User, UserRole
from app.modules.bookings.models import Booking, BookingStatus
from app.modules.dashboard.schemas import DashboardStats
from app.modules.vehicles.models import Vehicle, VehicleStatus

REVENUE_STATUSES = [
    BookingStatus.PENDING,
    BookingStatus.CONFIRMED,
    BookingStatus.RUNNING,
    BookingStatus.COMPLETED,
]


async def get_dashboard_stats() -> DashboardStats:
    now = datetime.now(timezone.utc)
    day_start = datetime.combine(now.date(), time.min, tzinfo=timezone.utc)
    day_end = datetime.combine(now.date(), time.max, tzinfo=timezone.utc)

    today_pickups = await Booking.find(
        Booking.pickup_datetime >= day_start,
        Booking.pickup_datetime <= day_end,
        In(Booking.status, [BookingStatus.PENDING, BookingStatus.CONFIRMED]),
    ).count()

    today_returns = await Booking.find(
        Booking.return_datetime >= day_start,
        Booking.return_datetime <= day_end,
        Booking.status == BookingStatus.RUNNING,
    ).count()

    total_vehicles = await Vehicle.find(Vehicle.is_active == True).count()
    available_vehicles = await Vehicle.find(Vehicle.status == VehicleStatus.AVAILABLE).count()
    booked_vehicles = await Vehicle.find(Vehicle.status == VehicleStatus.BOOKED).count()
    maintenance_vehicles = await Vehicle.find(Vehicle.status == VehicleStatus.MAINTENANCE).count()
    inactive_vehicles = await Vehicle.find(Vehicle.status == VehicleStatus.INACTIVE).count()

    total_customers = await User.find(User.role == UserRole.CUSTOMER).count()

    pending_bookings = await Booking.find(Booking.status == BookingStatus.PENDING).count()
    confirmed_bookings = await Booking.find(Booking.status == BookingStatus.CONFIRMED).count()
    running_bookings = await Booking.find(Booking.status == BookingStatus.RUNNING).count()

    revenue_bookings = await Booking.find(In(Booking.status, REVENUE_STATUSES)).to_list()
    projected_revenue = round(sum(b.subtotal for b in revenue_bookings), 2)

    return DashboardStats(
        today_pickups=today_pickups,
        today_returns=today_returns,
        total_vehicles=total_vehicles,
        available_vehicles=available_vehicles,
        booked_vehicles=booked_vehicles,
        maintenance_vehicles=maintenance_vehicles,
        inactive_vehicles=inactive_vehicles,
        total_customers=total_customers,
        pending_bookings=pending_bookings,
        confirmed_bookings=confirmed_bookings,
        running_bookings=running_bookings,
        projected_revenue=projected_revenue,
    )
