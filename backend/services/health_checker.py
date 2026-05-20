"""Determine service status via HTTP health check, Docker state, then log keywords."""

import asyncio
import logging
from dataclasses import dataclass

import httpx

from ..config import ServiceConfig, get_settings
from .docker_client import get_client
from .log_reader import read_logs

logger = logging.getLogger(__name__)

RUNNING = "running"
STOPPED = "stopped"
ERROR = "error"
UNKNOWN = "unknown"


@dataclass
class HealthResult:
    status: str
    detail: str
    last_log: str = ""


def _container_name(service: ServiceConfig) -> str:
    return service.container_name or service.id


async def _http_health(url: str) -> HealthResult | None:
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=settings.health_timeout) as client:
            resp = await client.get(url)
        if resp.status_code == 200:
            return HealthResult(RUNNING, f"HTTP 200 from {url}")
        return HealthResult(ERROR, f"HTTP {resp.status_code} from {url}")
    except Exception as exc:
        logger.debug("HTTP health check failed for %s: %s", url, exc)
        return HealthResult(ERROR, f"health check failed: {type(exc).__name__}")


async def _docker_health(service: ServiceConfig) -> HealthResult | None:
    client = get_client()
    if client is None:
        return None
    try:
        container = await asyncio.to_thread(
            client.containers.get, _container_name(service)
        )
        state = container.status  # running | exited | created | paused ...
        if state == "running":
            return HealthResult(RUNNING, "container running")
        if state in ("exited", "created", "paused", "dead"):
            return HealthResult(STOPPED, f"container {state}")
        return HealthResult(UNKNOWN, f"container {state}")
    except Exception as exc:
        logger.debug("Docker health check failed for %s: %s", service.id, exc)
        return HealthResult(STOPPED, "container not found")


async def check_service(service: ServiceConfig) -> HealthResult:
    result: HealthResult | None = None

    if service.health_check_url:
        result = await _http_health(service.health_check_url)
    if result is None:
        result = await _docker_health(service)
    if result is None:
        result = HealthResult(UNKNOWN, "no health source available")

    # Inspect the last log lines for failure keywords + surface the tail.
    try:
        logs = await read_logs(service, tail=20)
    except Exception as exc:
        logger.warning("Could not read logs for %s during health check: %s", service.id, exc)
        logs = []

    # Don't surface orchestrator/Docker-infrastructure errors as if they
    # were the service's own activity (e.g. Docker daemon not running).
    infra_markers = (
        "docker api",
        "docker daemon",
        "dockerdesktoplinuxengine",
        "[orchestrator]",
        "cannot find the file specified",
    )
    real_logs = [
        ln for ln in logs if not any(m in ln.lower() for m in infra_markers)
    ]

    last_log = real_logs[-1] if real_logs else ""
    result.last_log = last_log
    logs = real_logs

    if result.status == RUNNING and logs:
        recent = " ".join(logs[-5:]).upper()
        if "CRITICAL" in recent or "ERROR" in recent or "TRACEBACK" in recent:
            result.status = ERROR
            result.detail = "error keyword found in recent logs"

    return result
