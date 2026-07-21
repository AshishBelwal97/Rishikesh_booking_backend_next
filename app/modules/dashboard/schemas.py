from pydantic import BaseModel


class DashboardStats(BaseModel):
    today_pickups: int
    today_returns: int

    total_vehicles: int
    available_vehicles: int
    booked_vehicles: int
    maintenance_vehicles: int
    inactive_vehicles: int

    total_customers: int
    pending_bookings: int
    confirmed_bookings: int
    running_bookings: int

    projected_revenue: float
