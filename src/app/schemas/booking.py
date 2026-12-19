from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Pagination


class CreateBookingRequest(BaseModel):
    resource_id: int = Field(ge=1)
    starts_at: datetime
    ends_at: datetime
    comment: str | None = Field(default=None, max_length=500)


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resource_id: int
    user_id: int
    starts_at: datetime
    ends_at: datetime
    status: Literal["pending", "confirmed", "cancelled"]
    comment: str | None
    created_at: datetime
    calendar_data_stale: bool = False


class BookingList(BaseModel):
    data: list[BookingResponse]
    pagination: Pagination
