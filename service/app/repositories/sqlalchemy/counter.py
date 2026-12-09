from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.counter import Counter
from app.repositories.sqlalchemy.base import BaseSQLAlchemyRepository


class SQLAlchemyCounterRepository(BaseSQLAlchemyRepository[Counter]):
    model = Counter

    async def increment(self, name: str = "visits") -> int:
        stmt = (
            update(self.model)
            .where(self.model.name == name)
            .values(value=self.model.value + 1)
            .returning(self.model.value)
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.scalar_one()

    async def get(self, name: str = "visits") -> int:
        stmt = select(self.model.value).where(self.model.name == name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() or 0