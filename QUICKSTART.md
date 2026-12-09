# Быстрый старт

## 🚀 Локальная разработка

### 1. Подготовка

```bash
cd service

# Установить зависимости
uv sync

# Создать .env файл
cp .env.example .env
# Отредактируйте .env под свои настройки
```

### 2. Запуск PostgreSQL

```bash
# Из корня lab/
docker compose up -d postgres

# Дождаться healthy
docker compose ps
```

### 3. Миграции

```bash
cd service
uv run alembic upgrade head
```

### 4. Запуск сервисов

**Терминал 1 - Service 1:**
```bash
cd service
INSTANCE_ID=instance-1 PORT=5001 uv run uvicorn app.main:app --port 5001
```

**Терминал 2 - Service 2:**
```bash
cd service
INSTANCE_ID=instance-2 PORT=5002 uv run uvicorn app.main:app --port 5002
```

**Терминал 3 - Service 3:**
```bash
cd service
INSTANCE_ID=instance-3 PORT=5003 uv run uvicorn app.main:app --port 5003
```

**Терминал 4 - Balancer:**
```bash
cd balancer
uv sync
INSTANCES=localhost:5001,localhost:5002,localhost:5003 \
  uv run python -m app.main
```

### 5. Проверка

```bash
# Health check
curl http://localhost:5001/health

# Balancer instances
curl http://localhost:8080/instances

# Round robin тест
curl http://localhost:8080/process  # instance-1
curl http://localhost:8080/process  # instance-2
curl http://localhost:8080/process  # instance-3
```

## 🐳 Docker (полный стек)

```bash
cd lab

# Собрать и запустить всё
docker compose up -d --build

# Проверить статус
docker compose ps

# Логи
docker compose logs -f service1 service2 service3 balancer

# Тесты
curl http://localhost:8080/instances
bash scripts/test_round_robin.sh
bash scripts/test_visits.sh
```

## 📊 Основные эндпоинты

### Service (прямой доступ или через balancer)

- `GET /health` - health check
- `GET /process` - вернуть instance_id
- `GET /visits` - получить счётчик посещений
- `POST /visits` - инкрементировать счётчик

### Balancer

- `GET /instances` - список экземпляров и их статус
- `POST /instances` - добавить экземпляр `{"host": "...", "port": ...}`
- `DELETE /instances/<host>:<port>` - удалить экземпляр
- `/*` - прокси на доступный экземпляр (Round Robin)

## 🔧 Полезные команды

### Миграции

```bash
# Создать новую миграцию
cd service
uv run alembic revision --autogenerate -m "description"

# Применить миграции
uv run alembic upgrade head

# Откатить последнюю миграцию
uv run alembic downgrade -1

# История миграций
uv run alembic history
uv run alembic current
```

### База данных

```bash
# Подключиться к PostgreSQL
docker exec -it lab_postgres psql -U lab -d lab

# Сбросить счётчик
UPDATE counters SET value = 0 WHERE name = 'visits';

# Посмотреть job_runs
SELECT * FROM job_runs ORDER BY started_at DESC LIMIT 10;
```

### Логи

```bash
# Все сервисы
docker compose logs -f

# Конкретный сервис
docker compose logs -f service1

# Только ошибки
docker compose logs service1 | grep ERROR

# Periodic job
docker compose logs -f service1 service2 service3 | grep "job executed"
```

## 🧪 Тестирование

### Round Robin

```bash
bash scripts/test_round_robin.sh
```

### Счётчик в БД

```bash
bash scripts/test_visits.sh
```

### Периодическая задача

```bash
# Смотреть execution job_runs в реальном времени
bash scripts/watch_job_runs.sh
```

## 🐛 Troubleshooting

### Сервис не стартует

```bash
# Проверить логи
docker compose logs service1

# Проверить подключение к БД
docker compose exec service1 python -c "
import asyncio
from app.di.container import container
from sqlalchemy.ext.asyncio import AsyncSession

async def test():
    async with container() as c:
        session = c.get(AsyncSession)
        result = await session.execute('SELECT 1')
        print('DB OK:', result.scalar())

asyncio.run(test())
"
```

### Миграции не применяются

```bash
# Проверить текущую версию
cd service
uv run alembic current

# Пересоздать БД (ОСТОРОЖНО!)
docker compose down -v
docker compose up -d postgres
docker compose up service1
```

### Balancer не видит сервисы

```bash
# Проверить health checks
curl http://localhost:8080/instances

# Логи health checker
docker compose logs balancer | grep healthcheck
```

## 📚 Документация API

После запуска сервисов доступна автоматическая документация:

- **Service**: http://localhost:5001/docs (Swagger UI)
- **Service**: http://localhost:5001/redoc (ReDoc)
- **Service**: http://localhost:5001/openapi.json (OpenAPI spec)

## 🎯 Структура проекта

```
lab/
├── docker-compose.yml       # PostgreSQL + 3 сервиса + балансировщик
├── pg/
│   └── init.sql            # Начальная схема (для dev)
├── service/                # FastAPI сервис
│   ├── app/
│   │   ├── main.py        # Точка входа (29 строк)
│   │   ├── config.py      # Pydantic Settings
│   │   ├── api/v1/        # Endpoints
│   │   ├── models/        # SQLAlchemy модели
│   │   ├── repositories/  # Репозитории с ORM
│   │   ├── di/            # Dependency Injection
│   │   ├── background/    # Периодическая задача
│   │   └── schemas/       # Pydantic схемы
│   ├── alembic/           # Миграции БД
│   ├── Dockerfile
│   ├── entrypoint.sh      # Запуск миграций + uvicorn
│   └── pyproject.toml
├── balancer/              # Round Robin балансировщик
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── registry.py
│   │   └── health_checker.py
│   ├── Dockerfile
│   └── pyproject.toml
└── scripts/               # Вспомогательные скрипты
```

## ⚡ Быстрые команды

```bash
# Полная перезапуск
docker compose down && docker compose up -d --build

# Только пересобрать сервисы
docker compose up -d --build service1 service2 service3

# Очистить все данные
docker compose down -v

# Экспорт логов
docker compose logs > logs.txt
```

---

**Готово!** Проект настроен и готов к работе. 🎉