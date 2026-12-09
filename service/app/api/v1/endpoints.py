from fastapi import APIRouter
from dishka.integrations.fastapi import FromDishka, inject

from app.config import settings
from app.repositories.sqlalchemy.counter import SQLAlchemyCounterRepository
from app.schemas.health import HealthResponse
from app.schemas.visits import VisitsResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", instance_id=settings.INSTANCE_ID)


@router.get("/process")
async def process() -> dict:
    return {"instance_id": settings.INSTANCE_ID}


@router.get("/visits", response_model=VisitsResponse)
@inject
async def visits_get(
    counter_repo: FromDishka[SQLAlchemyCounterRepository],
) -> VisitsResponse:
    value = await counter_repo.get()
    return VisitsResponse(instance_id=settings.INSTANCE_ID, value=value)


@router.post("/visits", response_model=VisitsResponse)
@inject
async def visits_post(
    counter_repo: FromDishka[SQLAlchemyCounterRepository],
) -> VisitsResponse:
    value = await counter_repo.increment()
    return VisitsResponse(instance_id=settings.INSTANCE_ID, value=value)