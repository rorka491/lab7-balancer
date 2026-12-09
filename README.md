# Лабораторная работа: горизонтальное масштабирование FastAPI-сервиса

Стек: **FastAPI + SQLAlchemy 2.0 (async) + Alembic + PostgreSQL 16 + asyncpg + dishka (DI) + Pydantic Settings + uv**, упаковка в Docker.

```
lab/
  docker-compose.yml       # postgres + service1..3 + balancer
  pg/init.sql              # таблицы counters, job_runs (для dev режима)
  service/                  # экземпляр сервиса
    Dockerfile
    pyproject.toml
    entrypoint.sh          # запуск миграций + uvicorn
    alembic.ini
    alembic/
      env.py
      versions/            # миграции схемы БД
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
  balancer/                 # балансировщик нагрузки
    Dockerfile
    pyproject.toml
    app/
      config.py             # список экземпляров, интервал healthcheck
      di.py
      registry.py            # реестр экземпляров + Round Robin
      health_checker.py      # фоновая проверка /health каждые 5 сек
      main.py                # /instances, прокси-маршрут
  scripts/                  # вспомогательные bash-скрипты для проверок
```

## Раздел I. PostgreSQL

```bash
cd lab
docker compose up -d postgres
docker compose ps        # дождаться healthy
```

Таблицы `counters` и `job_runs` создаются автоматически:
- **В Docker**: через Alembic миграции при старте сервиса (`entrypoint.sh`)
- **Для локальной разработки**: через `pg/init.sql` при первом старте контейнера

## Раздел II–III. Локальный запуск без Docker (через uv)

Полезно для разделов II–V "в чистом виде", до контейнеризации (Раздел VI).

Установите зависимости и запустите миграции:

```bash
cd lab/service
uv sync            # создаёт .venv и ставит зависимости из pyproject.toml

# Настройте .env файл (скопируйте из .env.example)
cp .env.example .env

# Запустите миграции
uv run alembic upgrade head
```

Запустите 3 экземпляра сервиса (БД должна быть поднята из Раздела I, порт 5432 опубликован на хост):

```bash
INSTANCE_ID=instance-1 PORT=5001 uv run uvicorn app.main:app &

INSTANCE_ID=instance-2 PORT=5002 uv run uvicorn app.main:app &

INSTANCE_ID=instance-3 PORT=5003 uv run uvicorn app.main:app &
```

Запустите балансировщик:

```bash
cd lab/balancer
uv sync
INSTANCES=localhost:5001,localhost:5002,localhost:5003 \
HEALTHCHECK_INTERVAL=5 BALANCER_PORT=8080 uv run python -m app.main &
```

Проверка базовых эндпоинтов:

```bash
curl http://localhost:5001/health
curl http://localhost:8080/instances
```

### Раздел III.4 — 9 запросов GET /process по очереди

```bash
bash lab/scripts/test_round_robin.sh
```
Ожидаемый результат: `instance-1, instance-2, instance-3, instance-1, ...`
(3 полных круга Round Robin).

### Раздел III.5 — отказ и восстановление экземпляра

```bash
# остановить instance-2 (найти PID или Ctrl+C соответствующего процесса)
kill %2                      # если запускали через `&` в том же шелле

sleep 6                      # дождаться очередной проверки /health (раз в 5 c)
curl http://localhost:8080/instances
bash lab/scripts/test_round_robin.sh   # запросы идут только на instance-1 и instance-3

# снова запустить instance-2
INSTANCE_ID=instance-2 PORT=5002 uv run --project lab/service uvicorn app.main:app &

sleep 6
curl http://localhost:8080/instances   # instance-2 снова "up"
```

## Раздел IV. Перевод в режим без состояния в процессе

### IV.1 — счётчик в памяти (до переноса в БД)

```bash
bash lab/scripts/test_visits.sh
```
Зафиксируйте в отчёте: счётчик у каждого экземпляра свой (например,
~10 на каждом при равномерном Round Robin), т.к. значение хранится в
переменной процесса.

> В текущей версии кода счётчик уже вынесен в PostgreSQL через SQLAlchemy ORM (см. `repositories/sqlalchemy/counter.py`,
> `SQLAlchemyCounterRepository`). Чтобы воспроизвести «до»-состояние для отчёта,
> временно замените реализацию на `self._value = 0` + `self._value += 1`
> в памяти (как написано в задании раздела II.3), прогоните тест, затем
> верните версию с БД — она и используется во всех остальных разделах.

### IV.2–3 — перенос в PostgreSQL и обнуление счётчика

```bash
docker exec -it lab_postgres psql -U lab -d lab -c \
  "UPDATE counters SET value = 0 WHERE name = 'visits';"

bash lab/scripts/test_visits.sh
```
Ожидаемый результат: все 3 ответа GET /visits показывают **value = 30**
независимо от instance_id — состояние теперь общее для всех экземпляров.

### IV.4 — переживаемость перезапуска

```bash
docker compose restart service1 service2 service3
curl http://localhost:8080/visits   # значение осталось прежним (30)
```

## Раздел V. Периодическая задача под распределённой блокировкой

Ключ блокировки (`JOB_LOCK_KEY=424242`) одинаков для всех экземпляров,
интервал — 10 секунд (`JOB_INTERVAL_SECONDS`).

```bash
docker compose up -d
bash lab/scripts/watch_job_runs.sh      # следит 2 минуты, выводит job_runs
```

В логах каждого экземпляра видно либо `job executed`, либо
`job skipped (lock busy or already done)` — видно, что реально
выполняет задачу только один экземпляр за интервал, остальные
пропускают либо из-за занятой блокировки, либо из-за уже
существующей записи для слота.

### V.5 — остановка «текущего лидера»

```bash
docker compose logs -f service1 service2 service3 | grep "job executed"
# определите, какой instance_id выполнил последний запуск, затем:
docker compose stop service2     # если лидером был instance-2

sleep 20
docker compose logs --tail=20 service1 service3 | grep "job executed"
# видно, что задачу теперь выполняет другой экземпляр
```

## Раздел VI. Полное развёртывание в Docker

```bash
cd lab
docker compose up -d --build
docker compose ps            # postgres healthy, остальные running

curl http://localhost:8080/instances
bash scripts/test_round_robin.sh
bash scripts/test_visits.sh
bash scripts/watch_job_runs.sh
```

На хост-машину опубликован **только порт балансировщика (8080)**
(плюс 5432 у postgres — удобно для проверок psql из отчёта; при желании
уберите `ports` у postgres, оставив только `expose`, чтобы наружу
торчал исключительно балансировщик).

### Проверка /instances как API управления пулом

```bash
# добавить экземпляр вручную
curl -X POST http://localhost:8080/instances \
  -H "Content-Type: application/json" \
  -d '{"host": "service1", "port": 5001}'

# удалить экземпляр из пула
curl -X DELETE http://localhost:8080/instances/service1:5001
```

## Архитектура

### SQLAlchemy 2.0 + asyncpg

- **AsyncEngine** и **async_sessionmaker** для асинхронной работы с БД
- Модели через **DeclarativeBase** с типизацией `Mapped[]`
- Репозитории наследуются от `BaseSQLAlchemyRepository`
- Все запросы через SQLAlchemy Core/ORM expressions (`select`, `update`, `insert`)

### Alembic миграции

- Версионирование схемы БД
- Автоматический запуск миграций при старте контейнера (`entrypoint.sh`)
- Поддержка async движка через `async_engine_from_config`

### Pydantic Settings

- Конфигурация через `.env` файлы
- Валидация типов на этапе загрузки
- Property для генерации `DATABASE_URL` из компонентов

### Dishka (DI)

- `SQLAlchemyProvider` (scope `APP`) создаёт один раз на процесс: `AsyncEngine`, `async_sessionmaker`
- `RepositoryProvider` (scope `REQUEST`, только в сервисе) создаёт на каждый HTTP-запрос лёгкие репозитории,
  которые получают `AsyncSession` из DI — это не мешает stateless-модели,
  т.к. между запросами ничего не хранится в них самих.
- Маршруты получают зависимости декларативно через `FromDishka[...]` и
  декоратор `@inject`, без глобальных синглтонов и без ручного
  прокидывания `session`/`config` по всем функциям.

### FastAPI + async background job

- Асинхронные endpoints через `async def`
- Периодическая задача через `asyncio.create_task()` в lifespan event
- Автоматическая валидация запросов/ответов через Pydantic модели (`schemas/`)