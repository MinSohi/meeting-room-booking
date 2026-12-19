from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import DomainError
from app.models import Booking, Equipment, Resource, resource_equipment
from app.repositories import equipment


async def create(session: AsyncSession, data):
    async with session.begin():
        item = Equipment(**data.model_dump())
        session.add(item)
        try:
            await session.flush()
        except IntegrityError as exc:
            raise DomainError(
                "EQUIPMENT_EXISTS", "Оборудование с таким названием уже существует", 409
            ) from exc
        await session.refresh(item)
        return item


async def list_all(session):
    return await equipment.list_all(session)


async def assign(session: AsyncSession, resource_id: int, equipment_id: int):
    async with session.begin():
        room = await session.scalar(
            select(Resource).where(Resource.id == resource_id).with_for_update()
        )
        item = await equipment.get(session, equipment_id)
        if room is None or item is None:
            raise DomainError("NOT_FOUND", "Переговорка или оборудование не найдены", 404)
        exists = await session.scalar(
            select(resource_equipment.c.resource_id).where(
                resource_equipment.c.resource_id == resource_id,
                resource_equipment.c.equipment_id == equipment_id,
            )
        )
        if exists:
            raise DomainError(
                "EQUIPMENT_ALREADY_ASSIGNED", "Оборудование уже назначено переговорке", 409
            )
        await session.execute(
            resource_equipment.insert().values(resource_id=resource_id, equipment_id=equipment_id)
        )
        await session.flush()
        return {"resource_id": resource_id, "equipment_id": equipment_id}


async def unassign(session: AsyncSession, resource_id: int, equipment_id: int):
    async with session.begin():
        room = await session.scalar(
            select(Resource).where(Resource.id == resource_id).with_for_update()
        )
        if room is None:
            raise DomainError("NOT_FOUND", "Переговорка не найдена", 404)
        active = await session.scalar(
            select(Booking.id)
            .where(Booking.resource_id == resource_id, Booking.status.in_(["pending", "confirmed"]))
            .limit(1)
        )
        if active:
            raise DomainError(
                "EQUIPMENT_IN_USE", "Нельзя удалить оборудование при активных бронях", 409
            )
        result = await session.execute(
            delete(resource_equipment).where(
                resource_equipment.c.resource_id == resource_id,
                resource_equipment.c.equipment_id == equipment_id,
            )
        )
        if result.rowcount == 0:
            raise DomainError("NOT_FOUND", "Связь оборудования не найдена", 404)
        return {"resource_id": resource_id, "equipment_id": equipment_id}
