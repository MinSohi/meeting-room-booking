import asyncio
import random
import time
from datetime import date

import httpx


class CalendarService:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self.cache: dict[date, tuple[bool, bool, float]] = {}
        self.lock = asyncio.Lock()

    async def is_working_day(self, day: date) -> tuple[bool, bool]:
        async with self.lock:
            if day in self.cache and self.cache[day][2] > time.monotonic():
                return self.cache[day][:2]
            for attempt in range(3):
                try:
                    response = await self.client.get(
                        f"/{day:%Y%m%d}",
                        timeout=httpx.Timeout(connect=1.5, read=2.5, write=1.5, pool=1.5),
                    )
                    if response.status_code >= 500:
                        if attempt < 2:
                            await asyncio.sleep(0.2 * (2**attempt) + random.uniform(0, 0.1))
                            continue
                        raise httpx.HTTPStatusError(
                            "calendar server error", request=response.request, response=response
                        )
                    response.raise_for_status()
                    value = response.text.strip()
                    if value not in {"0", "1"}:
                        raise ValueError("Invalid calendar response")
                    result = (value == "0", False)
                    self.cache[day] = (*result, time.monotonic() + 1.0)
                    return result
                except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
                    if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code < 500:
                        break
                    if attempt < 2:
                        await asyncio.sleep(0.2 * (2**attempt) + random.uniform(0, 0.1))
            result = (day.weekday() < 5, True)
            return result
