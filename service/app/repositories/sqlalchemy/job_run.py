from datetime import datetime
from sqlalchemy import select, text, insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job_run import JobRun
from app.repositories.sqlalchemy.base import BaseSQLAlchemyRepository


class SQLAlchemyJobRunRepository(BaseSQLAlchemyRepository[JobRun]):
    model = JobRun

    async def try_run_once(
        self, lock_key: int, slot: datetime, instance_id: str
    ) -> bool:
        async with self.session.begin():
            lock_result = await self.session.execute(
                text("SELECT pg_try_advisory_xact_lock(:key)"),
                {"key": lock_key},
            )
            locked = lock_result.scalar()
            if not locked:
                return False

            existing = await self.session.execute(
                select(self.model).where(self.model.slot == slot)
            )
            if existing.scalar_one_or_none() is not None:
                return False

            await self.session.execute(
                insert(self.model).values(slot=slot, instance_id=instance_id)
            )
            return True