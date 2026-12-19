import asyncio
from contextlib import asynccontextmanager
from uuid import uuid4
import httpx
import yaml
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.config import settings
from app.database import engine
from app.error_handlers import install_error_handlers
from app.routers import auth, resources, bookings, equipment
from app.services.calendar import CalendarService
from app.services.scheduler import expiration_worker


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = httpx.AsyncClient(base_url=settings.CALENDAR_BASE_URL.rstrip("/"))
    app.state.calendar = CalendarService(client)
    task = asyncio.create_task(expiration_worker())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        await client.aclose()
        await engine.dispose()


app = FastAPI(title="Meeting Room Booking API", version="1.0.0", lifespan=lifespan)
install_error_handlers(app)


@app.get("/openapi.yaml", include_in_schema=False)
async def openapi_yaml():
    from fastapi.responses import FileResponse
    return FileResponse(Path(__file__).resolve().parents[2] / "openapi.yaml", media_type="application/yaml")


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    contract_path = Path(__file__).resolve().parents[2] / "openapi.yaml"
    with contract_path.open(encoding="utf-8") as file:
        app.openapi_schema = yaml.safe_load(file)
    return app.openapi_schema


app.openapi = custom_openapi


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request.state.request_id = "req_" + uuid4().hex[:12]
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.get("/health", include_in_schema=True)
@app.get("/api/v1/health", include_in_schema=False)
async def health():
    return {"status": "ok"}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(resources.router, prefix="/api/v1")
app.include_router(bookings.router, prefix="/api/v1")
app.include_router(equipment.router, prefix="/api/v1")
