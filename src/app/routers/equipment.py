from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import admin_user, current_user
from app.schemas.equipment import EquipmentCreate, EquipmentResponse
from app.services import equipment

router = APIRouter(tags=["equipment"])


@router.get("/equipment", response_model=list[EquipmentResponse])
async def list_equipment(session: AsyncSession = Depends(get_db), user=Depends(current_user)):
    return await equipment.list_all(session)


@router.post("/equipment", response_model=EquipmentResponse, status_code=201)
async def create_equipment(
    data: EquipmentCreate, session: AsyncSession = Depends(get_db), user=Depends(admin_user)
):
    return await equipment.create(session, data)


@router.put("/resources/{resource_id}/equipment/{equipment_id}")
async def assign_equipment(
    resource_id: int,
    equipment_id: int,
    session: AsyncSession = Depends(get_db),
    user=Depends(admin_user),
):
    return await equipment.assign(session, resource_id, equipment_id)


@router.delete("/resources/{resource_id}/equipment/{equipment_id}")
async def unassign_equipment(
    resource_id: int,
    equipment_id: int,
    session: AsyncSession = Depends(get_db),
    user=Depends(admin_user),
):
    return await equipment.unassign(session, resource_id, equipment_id)
