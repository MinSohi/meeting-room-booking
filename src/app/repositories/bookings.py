from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking


async def get(session: AsyncSession, booking_id: int):
    return await session.get(Booking, booking_id)


async def overlaps(session: AsyncSession, resource_id: int, starts_at, ends_at):
    stmt = (
        select(Booking.id)
        .where(
            Booking.resource_id == resource_id,
            Booking.status.in_(["pending", "confirmed"]),
            Booking.starts_at < ends_at,
            Booking.ends_at > starts_at,
        )
        .limit(1)
    )
    return await session.scalar(stmt) is not None


async def active_count(session: AsyncSession, user_id: int):
    stmt = (
        select(func.count())
        .select_from(Booking)
        .where(Booking.user_id == user_id, Booking.status.in_(["pending", "confirmed"]))
    )
    return await session.scalar(stmt) or 0


async def list_page(
    session: AsyncSession,
    user_id: int,
    limit: int,
    offset: int,
    resource_id=None,
    status=None,
    start_from=None,
    start_to=None,
    sort="starts_at",
):
    stmt = select(Booking).where(Booking.user_id == user_id)
    count_stmt = select(func.count()).select_from(Booking).where(Booking.user_id == user_id)
    filters = []
    if resource_id is not None:
        filters.append(Booking.resource_id == resource_id)
    if status is not None:
        filters.append(Booking.status == status)
    if start_from is not None:
        filters.append(Booking.starts_at >= start_from)
    if start_to is not None:
        filters.append(Booking.starts_at < start_to)
    for condition in filters:
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)
    total = await session.scalar(count_stmt) or 0
    field = Booking.created_at if sort.lstrip("-") == "created_at" else Booking.starts_at
    stmt = (
        stmt.order_by(field.desc() if sort.startswith("-") else field.asc())
        .offset(offset)
        .limit(limit)
    )
    return (await session.scalars(stmt)).all(), total


async def expire_pending(session: AsyncSession):
    await session.execute(
        update(Booking)
        .where(
            Booking.status == "pending",
            Booking.created_at <= func.now() - func.make_interval(0, 0, 0, 0, 0, 15, 0),
        )
        .values(status="cancelled")
    )
