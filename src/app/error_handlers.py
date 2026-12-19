from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions import DomainError


def install_error_handlers(app: FastAPI):
    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                    "request_id": getattr(request.state, "request_id", "req_" + uuid4().hex[:8]),
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        details = []
        for item in exc.errors():
            loc = [
                str(x) for x in item.get("loc", ()) if x not in ("body", "query", "path", "header")
            ]
            details.append(
                {
                    "field": ".".join(loc),
                    "issue": str(item.get("type", "validation_error")),
                    "message": str(item.get("msg", "Некорректное значение")),
                }
            )
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Некорректные данные запроса",
                    "details": details,
                    "request_id": getattr(request.state, "request_id", "req_" + uuid4().hex[:8]),
                }
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Внутренняя ошибка сервиса",
                    "details": [],
                    "request_id": getattr(request.state, "request_id", "req_" + uuid4().hex[:8]),
                }
            },
        )
