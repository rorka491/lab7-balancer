from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.sqlalchemy.counter import SQLAlchemyCounterRepository
from app.repositories.sqlalchemy.job_run import SQLAlchemyJobRunRepository


class RepositoryProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def counter_repository(
        self, 
        session: AsyncSession
    ) -> SQLAlchemyCounterRepository:
        return SQLAlchemyCounterRepository(session=session)

    @provide(scope=Scope.REQUEST)
    def job_run_repository(
        self, 
        session: AsyncSession
    ) -> SQLAlchemyJobRunRepository:
        return SQLAlchemyJobRunRepository(session=session)