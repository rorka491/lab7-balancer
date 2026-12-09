from typing import Generic, TypeVar
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.base import Base

M = TypeVar("M", bound=Base)


class BaseSQLAlchemyRepository(Generic[M]):
    model: type[M]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save(self, obj: M) -> M:
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def delete(self, obj: M) -> None:
        await self.session.delete(obj)
        await self.session.flush()