from dishka import make_async_container

from app.di.sqlalchemy import SQLAlchemyProvider
from app.di.repositories import RepositoryProvider


def make_container():
    return make_async_container(
        SQLAlchemyProvider(),
        RepositoryProvider(),
    )


# Один контейнер для всего приложения
container = make_container()