import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import SessionLocal
from app.exceptions import DomainError
from app.repositories.users import by_id

bearer = HTTPBearer(auto_error=False)


async def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise DomainError("UNAUTHORIZED", "Требуется авторизация", 401)
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=["HS256"])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise DomainError("UNAUTHORIZED", "Недействительный токен", 401)
    async with SessionLocal() as session:
        user = await by_id(session, user_id)
    if user is None:
        raise DomainError("UNAUTHORIZED", "Пользователь не найден", 401)
    return user


def admin_user(user=Depends(current_user)):
    if user.role != "admin":
        raise DomainError("FORBIDDEN", "Операция доступна только администратору", 403)
    return user
