import json
import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
# PROJECT_ROOT is the orchestrator-hub/ dir. It can be overridden so that
# relative paths in config.json (../threads_bot/...) resolve correctly
# when running inside a container where code lives at a different path.
PROJECT_ROOT = Path(os.getenv("ORCH_PROJECT_ROOT", BASE_DIR.parent))
CONFIG_PATH = Path(os.getenv("ORCHESTRATOR_CONFIG", PROJECT_ROOT / "config.json"))


class ServiceConfig(BaseModel):
    id: str
    name: str
    icon: str
    repo_url: Optional[str] = None
    external_url: Optional[str] = None
    health_check_url: Optional[str] = None
    container_name: Optional[str] = None
    start_command: str
    stop_command: str
    restart_command: Optional[str] = None
    log_command: str
    env_file: Optional[str] = None


class Settings:
    """Orchestrator runtime settings, sourced from environment variables."""

    def __init__(self) -> None:
        self.auth_username: str = os.getenv("ORCH_USERNAME", "admin")
        self.auth_password: str = os.getenv("ORCH_PASSWORD", "admin")
        self.secret_key: str = os.getenv("ORCH_SECRET_KEY", "change-me-in-production")
        self.health_timeout: float = float(os.getenv("ORCH_HEALTH_TIMEOUT", "5"))
        self.poll_interval: int = int(os.getenv("ORCH_POLL_INTERVAL", "5"))
        # Directory commands like `docker-compose up` should run from.
        self.compose_dir: str = os.getenv("ORCH_COMPOSE_DIR", str(PROJECT_ROOT))


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_services() -> List[ServiceConfig]:
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return [ServiceConfig(**item) for item in raw]


def get_service(service_id: str) -> Optional[ServiceConfig]:
    for svc in get_services():
        if svc.id == service_id:
            return svc
    return None
