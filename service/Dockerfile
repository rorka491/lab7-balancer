FROM python:3.12-slim

# uv — быстрый менеджер пакетов/окружений Python
RUN pip install --no-cache-dir uv

WORKDIR /app

# Сначала только манифест зависимостей — слой кэшируется, пока он не меняется
COPY pyproject.toml ./
RUN uv pip install --system --no-cache -r pyproject.toml

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./
COPY entrypoint.sh ./

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN chmod +x entrypoint.sh

# PORT и INSTANCE_ID передаются через environment в docker-compose.yml
ENTRYPOINT ["./entrypoint.sh"]
