from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Equipment


async def get(session: AsyncSession, equipment_id: int):
    return await session.get(Equipment, equipment_id)


async def list_all(session: AsyncSession):
    return (await session.scalars(select(Equipment).order_by(Equipment.name))).all()
