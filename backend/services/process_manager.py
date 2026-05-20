"""Start / stop / restart services via Docker SDK, falling back to shell commands."""

import asyncio
import logging
from typing import Tuple

from ..config import ServiceConfig, get_settings
from .docker_client import get_client

logger = logging.getLogger(__name__)


def _container_name(service: ServiceConfig) -> str:
    return service.container_name or service.id


_COMMAND_TIMEOUT = 60  # seconds


async def _run_command(command: str) -> Tuple[bool, str]:
    settings = get_settings()
    proc = None
    try:
        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=settings.compose_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=_COMMAND_TIMEOUT)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            logger.error("Command timed out after %ds: %s", _COMMAND_TIMEOUT, command)
            return False, f"command timed out after {_COMMAND_TIMEOUT}s"
        out = stdout.decode("utf-8", errors="replace").strip()
        return proc.returncode == 0, out
    except Exception as exc:
        logger.exception("Failed to run command: %s", command)
        return False, str(exc)


async def start_service(service: ServiceConfig) -> Tuple[bool, str]:
    client = get_client()
    if client is not None:
        try:
            container = await asyncio.to_thread(
                client.containers.get, _container_name(service)
            )
            await asyncio.to_thread(container.start)
            return True, f"{service.name} started"
        except Exception as exc:
            logger.debug("Docker start failed for %s, falling back to compose: %s", service.id, exc)
    return await _run_command(service.start_command)


async def stop_service(service: ServiceConfig) -> Tuple[bool, str]:
    client = get_client()
    if client is not None:
        try:
            container = await asyncio.to_thread(
                client.containers.get, _container_name(service)
            )
            await asyncio.to_thread(container.stop)
            return True, f"{service.name} stopped"
        except Exception as exc:
            logger.debug("Docker stop failed for %s, falling back to compose: %s", service.id, exc)
    return await _run_command(service.stop_command)


async def restart_service(service: ServiceConfig) -> Tuple[bool, str]:
    client = get_client()
    if client is not None:
        try:
            container = await asyncio.to_thread(
                client.containers.get, _container_name(service)
            )
            await asyncio.to_thread(container.restart)
            return True, f"{service.name} restarted"
        except Exception as exc:
            logger.debug("Docker restart failed for %s, falling back to compose: %s", service.id, exc)
    if service.restart_command:
        return await _run_command(service.restart_command)
    ok_stop, _ = await stop_service(service)
    ok_start, msg = await start_service(service)
    return (ok_stop and ok_start), msg
