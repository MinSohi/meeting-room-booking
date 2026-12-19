from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def by_username(session: AsyncSession, username: str):
    return await session.scalar(select(User).where(User.username == username))


async def by_id(session: AsyncSession, user_id: int, lock: bool = False):
    stmt = select(User).where(User.id == user_id)
    if lock:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt)
