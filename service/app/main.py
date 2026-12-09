import logging

from fastapi import FastAPI
from dishka.integrations.fastapi import setup_dishka

from app.config import settings
from app.di.container import container
from app.api.v1.routers import router
from app.lifespan import lifespan

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
)

app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)
setup_dishka(container=container, app=app)
app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)