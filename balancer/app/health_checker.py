import logging
import threading

import requests

from .registry import InstanceRegistry

logger = logging.getLogger("healthcheck")


def run_health_checks(
    registry: InstanceRegistry,
    interval: int,
    stop_event: threading.Event,
    timeout: float = 2.0,
) -> None:
    """Каждые interval секунд опрашивает GET /health у всех известных
    экземпляров (включая уже помеченные недоступными — чтобы обнаружить
    их восстановление) и обновляет статус в реестре.
    """
    while not stop_event.is_set():
        for inst in registry.snapshot():
            healthy = False
            try:
                resp = requests.get(f"{inst.base_url}/health", timeout=timeout)
                healthy = resp.status_code == 200
            except requests.RequestException as exc:
                logger.debug("health check failed for %s: %s", inst.key, exc)

            if healthy != inst.healthy:
                logger.info(
                    "instance %s status changed: %s -> %s",
                    inst.key,
                    "up" if inst.healthy else "down",
                    "up" if healthy else "down",
                )
            registry.set_health(inst.host, inst.port, healthy)

        stop_event.wait(interval)
