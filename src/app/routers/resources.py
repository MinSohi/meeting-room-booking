from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import admin_user, current_user
from app.models import User
from app.schemas.resource import (
    AvailabilityResponse,
    CreateResourceRequest,
    ResourceList,
    ResourceResponse,
)
from app.services import bookings, resources

router = APIRouter(prefix="/resources", tags=["resources"])


@router.get("", response_model=ResourceList)
async def list_resources(
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
    is_active: bool | None = None,
    equipment: str | None = None,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(current_user),
):
    limit = min(limit, 100)
    ids = [int(x) for x in equipment.split(",") if x.strip().isdigit()] if equipment else None
    rows, total = await resources.list_resources(session, limit, offset, is_active, ids)
    return {
        "data": rows,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
        },
    }


@router.post("", response_model=ResourceResponse, status_code=201)
async def create_resource(
    data: CreateResourceRequest,
    response: Response,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(admin_user),
):
    item = await resources.create_resource(session, data)
    response.headers["Location"] = f"/api/v1/resources/{item.id}"
    return item


@router.get("/{resource_id}", response_model=ResourceResponse)
async def get_resource(
    resource_id: int, session: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    return await resources.get_resource(session, resource_id)


@router.get("/{resource_id}/availability", response_model=AvailabilityResponse)
async def get_availability(
    resource_id: int,
    date: date,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(current_user),
):
    return await bookings.availability(session, resource_id, date)
