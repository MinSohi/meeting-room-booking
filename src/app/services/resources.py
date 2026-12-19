from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import DomainError
from app.models import Resource
from app.repositories import resources


async def create_resource(session: AsyncSession, data):
    async with session.begin():
        item = Resource(**data.model_dump())
        session.add(item)
        await session.flush()
        await session.refresh(item)
        return item


async def get_resource(session, resource_id):
    item = await resources.get(session, resource_id)
    if item is None:
        raise DomainError("NOT_FOUND", "Переговорка не найдена", 404)
    return item


async def list_resources(session, limit, offset, is_active=None, equipment_ids=None):
    return await resources.list_page(session, limit, offset, is_active, equipment_ids)
