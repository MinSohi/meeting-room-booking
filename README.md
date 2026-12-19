# Meeting Room Booking API

Асинхронный backend-сервис бронирования переговорных комнат. Реализует контракт `openapi.yaml` и расширение «Оборудование переговорок».

## Запуск

1. Скопируйте `.env.example` в `.env`.
2. Задайте уникальные `POSTGRES_PASSWORD` и `SECRET_KEY`.
3. Выполните `docker compose up -d --build`.
4. Swagger: http://localhost:8000/docs ; OpenAPI: http://localhost:8000/openapi.json ; health: http://localhost:8000/health.

Миграции выполняются автоматически при старте API. Начальные пользователи: `alice/alice-secret`, `bob/bob-secret`, `admin/admin-secret`.

## Архитектура

`routers -> services -> repositories -> PostgreSQL`. Внешний производственный календарь вызывается через один `httpx.AsyncClient`, созданный в lifespan приложения. Схемы API отделены от ORM-моделей.

## Тесты

При запущенном Compose:

```bash
BASE_URL=http://localhost:8000/api/v1 CALENDAR_STUB_URL=http://localhost:9000 pytest tests/acceptance -v
pytest tests/unit -v
```

## API

Ядро: `openapi.yaml`. Расширение: `GET/POST /api/v1/equipment`, `PUT/DELETE /api/v1/resources/{resource_id}/equipment/{equipment_id}`. Для фильтра комнат передавайте `equipment` — список ID оборудования через запятую.

## Технологии

Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2 async, PostgreSQL, asyncpg, Alembic, httpx, JWT, scrypt password hashing, pytest, Docker Compose.
