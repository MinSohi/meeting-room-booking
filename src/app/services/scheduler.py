import asyncio

from app.database import SessionLocal
from app.repositories.bookings import expire_pending


async def expiration_worker():
    while True:
        try:
            async with SessionLocal() as session:
                async with session.begin():
                    await expire_pending(session)
        except asyncio.CancelledError:
            raise
        except Exception:
            # Ошибка одного цикла не останавливает последующие проверки.
            pass
        await asyncio.sleep(10)
