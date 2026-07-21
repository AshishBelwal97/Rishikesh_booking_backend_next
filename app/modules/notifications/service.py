import asyncio
import logging

from twilio.rest import Client

from app.core.config import settings

logger = logging.getLogger(__name__)


def _is_configured() -> bool:
    return bool(
        settings.twilio_account_sid
        and settings.twilio_auth_token
        and settings.twilio_whatsapp_from
        and settings.admin_whatsapp_number
    )


def _send_sync(to: str, body: str) -> None:
    client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    client.messages.create(from_=settings.twilio_whatsapp_from, to=to, body=body)


async def send_whatsapp_to_admin(body: str) -> None:
    """Best-effort WhatsApp notification to the admin. Never raises —
    a notification failure must never break the action that triggered it
    (e.g. a booking should still succeed even if this fails)."""
    if not _is_configured():
        logger.info("WhatsApp notifications not configured, skipping: %s", body)
        return

    try:
        await asyncio.to_thread(_send_sync, settings.admin_whatsapp_number, body)
    except Exception:
        logger.exception("Failed to send WhatsApp notification")


def format_new_booking_message(
    *,
    customer_name: str,
    customer_phone: str,
    vehicle_name: str,
    pickup: str,
    return_: str,
    subtotal: float,
) -> str:
    return (
        "🛵 New Booking Alert!\n\n"
        f"{customer_name} ({customer_phone}) booked {vehicle_name}.\n\n"
        f"📅 Pickup: {pickup}\n"
        f"📅 Return: {return_}\n"
        f"💰 Amount: ₹{subtotal}\n\n"
        "Check the admin panel to confirm."
    )
