# Changelog

## [2.0.0] - 2026-12-09

### 🚀 Major Refactoring

#### Service (Flask → FastAPI + SQLAlchemy)
- **Миграция на FastAPI**: асинхронный веб-фреймворк с автоматической валидацией
- **SQLAlchemy 2.0 (async)**: заменён psycopg3 + ConnectionPool на async SQLAlchemy + asyncpg
- **Alembic миграции**: версионирование схемы БД вместо init.sql
- **Pydantic Settings**: конфигурация через .env файлы с валидацией типов
- **ORM репозитории**: все запросы через SQLAlchemy Core/ORM expressions
- **Модульная структура**: разделение на models, repositories, api, di, background, schemas
- **Асинхронный background job**: asyncio.create_task() вместо threading

#### Структура кода
```
app/
  main.py              # минимальный: FastAPI(), setup_dishka
  config.py            # Pydantic Settings
  di/
    container.py       # make_container()
    sqlalchemy.py      # SQLAlchemyProvider (engine, session)
    repositories.py    # RepositoryProvider
  models/
    base.py            # Base
    counter.py         # Counter model
    job_run.py         # JobRun model
  repositories/
    sqlalchemy/
      base.py          # BaseSQLAlchemyRepository
      counter.py       # SQLAlchemyCounterRepository
      job_run.py       # SQLAlchemyJobRunRepository
  api/
    v1/
      routers.py       # главный роутер
      endpoints.py     # /health, /process, /visits
  background/
    job.py             # run_periodic_job (async)
  schemas/
    health.py
    visits.py
```

#### Balancer
- **Pydantic Settings**: конфигурация через .env файлы
- **Улучшенная структура**: абсолютные импорты, разделение ответственности

#### Инфраструктура
- **entrypoint.sh**: автоматический запуск миграций перед стартом сервиса
- **docker-compose.yml**: раздельные env переменные для PostgreSQL вместо DATABASE_URL
- **.env.example**: шаблоны конфигурации для разработки

### 📦 Зависимости

#### Service
- fastapi>=0.115,<1.0
- uvicorn[standard]>=0.30,<1.0
- sqlalchemy[asyncio]>=2.0,<3.0
- asyncpg>=0.29,<1.0
- alembic>=1.13,<2.0
- pydantic-settings>=2.0,<3.0
- dishka>=1.4,<2.0

#### Balancer
- flask>=3.0,<4.0
- dishka>=1.4,<2.0
- requests>=2.31,<3.0
- pydantic-settings>=2.0,<3.0

### 🔧 Миграция

1. Установите новые зависимости: `uv sync`
2. Скопируйте `.env.example` в `.env` и настройте параметры
3. Запустите миграции: `alembic upgrade head`
4. В Docker миграции запускаются автоматически через `entrypoint.sh`

### ✨ Преимущества

- **Async/await**: полная асинхронность от endpoint до БД
- **Типобезопасность**: SQLAlchemy Mapped[] + Pydantic модели
- **Автоматические миграции**: версионирование схемы БД
- **Конфигурация через .env**: ease of deployment
- **Чистая архитектура**: разделение на слои (models, repos, api)
- **Docker-ready**: готово к продакшн деплою

### 🐛 Breaking Changes

- Удалён psycopg3 и psycopg-pool
- Изменён формат конфигурации (DATABASE_URL → компоненты)
- Flask endpoints → FastAPI (async)
- Синхронные репозитории → асинхронные

### 📝 Migration Guide

Старый код:
```python
from psycopg_pool import ConnectionPool

class CounterRepository:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool
    
    def increment(self, name: str = "visits") -> int:
        with self._pool.connection() as conn:
            cur = conn.execute(
                "UPDATE counters SET value = value + 1 WHERE name = %s RETURNING value",
                (name,),
            )
            row = cur.fetchone()
            conn.commit()
            return row[0] if row else 0
```

Новый код:
```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.counter import Counter

class SQLAlchemyCounterRepository(BaseSQLAlchemyRepository[Counter]):
    model = Counter
    
    async def increment(self, name: str = "visits") -> int:
        stmt = (
            update(Counter)
            .where(Counter.name == name)
            .values(value=Counter.value + 1)
            .returning(Counter.value)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.scalar_one()
```
