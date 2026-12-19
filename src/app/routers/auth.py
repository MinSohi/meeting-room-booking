from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.auth import TokenRequest, TokenResponse
from app.services.auth import authenticate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token", response_model=TokenResponse)
async def issue_token(data: TokenRequest, session: AsyncSession = Depends(get_db)):
    return {
        "access_token": await authenticate(session, data.username, data.password),
        "token_type": "bearer",
    }
