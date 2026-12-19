from datetime import datetime

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import current_user
from app.models import User
from app.schemas.booking import BookingList, BookingResponse, CreateBookingRequest
from app.services import bookings

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=201)
async def create_booking(
    data: CreateBookingRequest,
    response: Response,
    request: Request,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    session: AsyncSession = Depends(get_db),
    user: User = Depends(current_user),
):
    calendar = request.app.state.calendar
    item, repeated = await bookings.create_booking(session, user, data, idempotency_key, calendar)
    response.headers["Location"] = f"/api/v1/bookings/{item.id}"
    return item


@router.get("", response_model=BookingList)
async def list_bookings(
    limit: int = Query(20, ge=1),
    offset: int = Query(0, ge=0),
    resource_id: int | None = None,
    status: str | None = Query(None, pattern="^(pending|confirmed|cancelled)$"),
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = None,
    sort: str = "starts_at",
    session: AsyncSession = Depends(get_db),
    user: User = Depends(current_user),
):
    if (
        sort.lstrip("-") not in {"starts_at", "created_at"}
        or sort.count("-") > 1
        or (sort.startswith("-") and sort[1:] not in {"starts_at", "created_at"})
    ):
        from app.exceptions import DomainError

        raise DomainError("INVALID_REQUEST", "Недопустимое значение параметра sort", 400)
    if to is not None and from_ is not None and to <= from_:
        from app.exceptions import DomainError

        raise DomainError("INVALID_REQUEST", "Параметр to должен быть больше from", 400)
    limit = min(limit, 100)
    rows, total = await bookings.list_bookings(
        session, user.id, limit, offset, resource_id, status, from_, to, sort
    )
    return {
        "data": rows,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
        },
    }


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(
    booking_id: int, session: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    item = await bookings.get_booking(session, booking_id)
    from app.exceptions import DomainError

    if item.user_id != user.id and user.role != "admin":
        raise DomainError("FORBIDDEN", "Нет доступа к этой брони", 403)
    return item


@router.post("/{booking_id}/confirm", response_model=BookingResponse)
async def confirm_booking(
    booking_id: int, session: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    return await bookings.change_status(session, user, booking_id, "confirmed")


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: int, session: AsyncSession = Depends(get_db), user: User = Depends(current_user)
):
    return await bookings.change_status(session, user, booking_id, "cancelled")
