from dishka import Provider, Scope, provide

from app.config import settings
from app.registry import InstanceRegistry


class AppProvider(Provider):
    scope = Scope.APP

    @provide
    def get_registry(self) -> InstanceRegistry:
        return InstanceRegistry(settings.initial_instances)