import asyncio
from collections.abc import AsyncIterable

from fastapi import FastAPI

from app.background.job import run_periodic_job
from app.di.container import container


async def lifespan(app: FastAPI) -> AsyncIterable[None]:
    # Контейнер уже инициализирован глобально
    task = asyncio.create_task(run_periodic_job())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass