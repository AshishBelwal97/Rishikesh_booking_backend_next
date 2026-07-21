"""One-off manual test for the WhatsApp notification wiring.

Run with: .venv/Scripts/python -m scripts.test_whatsapp
"""

import asyncio

from app.modules.notifications.service import _is_configured, send_whatsapp_to_admin


async def main():
    print("Configured:", _is_configured())
    await send_whatsapp_to_admin(
        "🧪 Test message from Rishikesh Scooty Rental — if you see this, WhatsApp "
        "notifications are wired up correctly!"
    )
    print("Send attempted — check backend logs above for success/failure, and check WhatsApp.")


if __name__ == "__main__":
    asyncio.run(main())
