import threading
from dataclasses import dataclass


@dataclass
class InstanceState:
    host: str
    port: int
    healthy: bool = True

    @property
    def key(self) -> str:
        return f"{self.host}:{self.port}"

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"


class InstanceRegistry:
    def __init__(self, initial: list[tuple[str, int]]) -> None:
        self._lock = threading.Lock()
        self._instances: dict[str, InstanceState] = {
            f"{host}:{port}": InstanceState(host, port) for host, port in initial
        }
        self._rr_index = 0

    def add(self, host: str, port: int) -> None:
        with self._lock:
            self._instances[f"{host}:{port}"] = InstanceState(host, port)

    def remove(self, host: str, port: int) -> bool:
        with self._lock:
            return self._instances.pop(f"{host}:{port}", None) is not None

    def set_health(self, host: str, port: int, healthy: bool) -> None:
        with self._lock:
            inst = self._instances.get(f"{host}:{port}")
            if inst is not None:
                inst.healthy = healthy

    def snapshot(self) -> list[InstanceState]:
        with self._lock:
            return list(self._instances.values())

    def next_active(self) -> InstanceState | None:
        """Возвращает следующий по очереди доступный экземпляр (Round Robin)."""
        with self._lock:
            active = [i for i in self._instances.values() if i.healthy]
            if not active:
                return None
            self._rr_index %= len(active)
            chosen = active[self._rr_index]
            self._rr_index = (self._rr_index + 1) % len(active)
            return chosen
