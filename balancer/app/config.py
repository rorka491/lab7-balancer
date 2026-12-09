from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    PROJECT_NAME: str = "Lab Balancer"

    INSTANCES: str = "localhost:5001,localhost:5002,localhost:5003"
    HEALTHCHECK_INTERVAL: int = 5
    REQUEST_TIMEOUT: float = 5.0
    BALANCER_PORT: int = 8080

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def initial_instances(self) -> list[tuple[str, int]]:
        instances: list[tuple[str, int]] = []
        for item in self.INSTANCES.split(","):
            item = item.strip()
            if not item:
                continue
            host, port = item.rsplit(":", 1)
            instances.append((host, int(port)))
        return instances


settings = Settings()