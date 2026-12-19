from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Equipment, Resource


async def get(session: AsyncSession, resource_id: int):
    return await session.get(Resource, resource_id)


async def list_page(
    session: AsyncSession, limit: int, offset: int, is_active=None, equipment_ids=None
):
    stmt = select(Resource)
    count_stmt = select(func.count()).select_from(Resource)
    if is_active is not None:
        stmt = stmt.where(Resource.is_active == is_active)
        count_stmt = count_stmt.where(Resource.is_active == is_active)
    if equipment_ids:
        for eid in equipment_ids:
            stmt = stmt.where(Resource.equipment.any(Equipment.id == eid))
            count_stmt = count_stmt.where(Resource.equipment.any(Equipment.id == eid))
    total = await session.scalar(count_stmt) or 0
    rows = (await session.scalars(stmt.order_by(Resource.id).offset(offset).limit(limit))).all()
    return rows, total
