import hashlib
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import DomainError
from app.models import Booking, IdempotencyKey, Resource
from app.repositories import bookings, idempotency, resources


def payload_hash(data: dict) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


async def create_booking(session: AsyncSession, user, data, key: str, calendar):
    normalized = data.model_dump(mode="json")
    digest = payload_hash(normalized)
    try:
        async with session.begin():
            # Сериализует создание броней одного пользователя и защищает лимит и idem.
            await session.execute(
                text("SELECT id FROM users WHERE id = :uid FOR UPDATE"), {"uid": user.id}
            )
            previous = await idempotency.get(session, user.id, key)
            if previous:
                if previous.request_hash != digest:
                    raise DomainError(
                        "IDEMPOTENCY_MISMATCH", "Ключ уже использован с другим телом запроса", 409
                    )
                existing = await bookings.get(session, previous.booking_id)
                return existing, True

            resource = await session.scalar(
                __import__("sqlalchemy")
                .select(Resource)
                .where(Resource.id == data.resource_id)
                .with_for_update()
            )
            if resource is None:
                raise DomainError("NOT_FOUND", "Переговорка не найдена", 404)
            if not resource.is_active:
                raise DomainError("RESOURCE_INACTIVE", "Переговорка неактивна", 409)

            start = data.starts_at
            end = data.ends_at
            if start.tzinfo is None or end.tzinfo is None:
                raise DomainError(
                    "VALIDATION_ERROR",
                    "Дата и время должны содержать часовой пояс",
                    422,
                    [
                        {
                            "field": "starts_at",
                            "issue": "timezone",
                            "message": "Укажите часовой пояс",
                        }
                    ],
                )
            start = start.astimezone(timezone.utc)
            end = end.astimezone(timezone.utc)
            now = datetime.now(timezone.utc)
            if start <= now:
                raise DomainError(
                    "VALIDATION_ERROR",
                    "Бронь должна начинаться в будущем",
                    422,
                    [
                        {
                            "field": "starts_at",
                            "issue": "business_rule",
                            "message": "Начало брони должно быть в будущем",
                        }
                    ],
                )
            duration = end - start
            if duration < timedelta(minutes=15) or duration > timedelta(hours=8) or end <= start:
                raise DomainError(
                    "VALIDATION_ERROR",
                    "Недопустимая длительность брони",
                    422,
                    [
                        {
                            "field": "ends_at",
                            "issue": "business_rule",
                            "message": "Длительность должна быть от 15 минут до 8 часов",
                        }
                    ],
                )
            if start.minute % 15 != 0 or start.second or start.microsecond:
                raise DomainError(
                    "VALIDATION_ERROR",
                    "Начало должно быть кратно 15 минутам",
                    422,
                    [
                        {
                            "field": "starts_at",
                            "issue": "business_rule",
                            "message": "Начало брони должно быть кратно 15 минутам",
                        }
                    ],
                )
            # Дата определяется по часовому поясу, переданному клиентом.
            local_day = data.starts_at.date()
            working, stale = await calendar.is_working_day(local_day)
            if not working:
                raise DomainError(
                    "NON_WORKING_DAY",
                    "Бронировать можно только в рабочий день",
                    422,
                    [
                        {
                            "field": "starts_at",
                            "issue": "business_rule",
                            "message": "Выбран нерабочий день",
                        }
                    ],
                )
            if await bookings.active_count(session, user.id) >= 5:
                raise DomainError(
                    "BOOKING_LIMIT_REACHED", "Нельзя иметь больше пяти активных броней", 409
                )
            if await bookings.overlaps(session, data.resource_id, start, end):
                raise DomainError("SLOT_TAKEN", "Это время уже занято", 409)
            item = Booking(
                resource_id=data.resource_id,
                user_id=user.id,
                starts_at=start,
                ends_at=end,
                status="pending",
                comment=data.comment,
                calendar_data_stale=stale,
            )
            session.add(item)
            await session.flush()
            session.add(
                IdempotencyKey(user_id=user.id, key=key, request_hash=digest, booking_id=item.id)
            )
            await session.flush()
            await session.refresh(item)
            return item, False
    except IntegrityError as exc:
        await session.rollback()
        # В этой модели единственное ожидаемое ограничение гонки — пересечение.
        raise DomainError("SLOT_TAKEN", "Это время уже занято", 409) from exc


async def get_booking(session, booking_id):
    item = await bookings.get(session, booking_id)
    if item is None:
        raise DomainError("NOT_FOUND", "Бронь не найдена", 404)
    return item


async def change_status(session: AsyncSession, user, booking_id: int, new_status: str):
    async with session.begin():
        item = await bookings.get(session, booking_id)
        if item is None:
            raise DomainError("NOT_FOUND", "Бронь не найдена", 404)
        if item.user_id != user.id:
            raise DomainError("FORBIDDEN", "Можно менять только собственные брони", 403)
        if item.status != "pending":
            raise DomainError("INVALID_STATE", "Недопустимый переход состояния брони", 409)
        item.status = new_status
        await session.flush()
        await session.refresh(item)
        return item


async def list_bookings(
    session,
    user_id,
    limit,
    offset,
    resource_id=None,
    status=None,
    start_from=None,
    start_to=None,
    sort="starts_at",
):
    return await bookings.list_page(
        session, user_id, limit, offset, resource_id, status, start_from, start_to, sort
    )


async def availability(session, resource_id, day):
    from datetime import time
    from zoneinfo import ZoneInfo

    item = await resources.get(session, resource_id)
    if item is None:
        raise DomainError("NOT_FOUND", "Переговорка не найдена", 404)
    tz = ZoneInfo("Europe/Moscow")
    start = datetime.combine(day, time(9, 0), tzinfo=tz)
    end = datetime.combine(day, time(18, 0), tzinfo=tz)
    rows = await session.scalars(
        __import__("sqlalchemy")
        .select(Booking)
        .where(
            Booking.resource_id == resource_id,
            Booking.status.in_(["pending", "confirmed"]),
            Booking.starts_at < end,
            Booking.ends_at > start,
        )
        .order_by(Booking.starts_at)
    )
    busy = list(rows)
    slots = []
    cursor = start
    for booking in busy:
        bstart = booking.starts_at.astimezone(tz)
        bend = booking.ends_at.astimezone(tz)
        while cursor + timedelta(minutes=15) <= min(bstart, end):
            slots.append({"starts_at": cursor, "ends_at": cursor + timedelta(minutes=15)})
            cursor += timedelta(minutes=15)
        cursor = max(cursor, bend)
    while cursor + timedelta(minutes=15) <= end:
        slots.append({"starts_at": cursor, "ends_at": cursor + timedelta(minutes=15)})
        cursor += timedelta(minutes=15)
    return {"resource_id": resource_id, "date": day, "slots": slots}
