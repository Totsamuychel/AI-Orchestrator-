"""Start / stop / restart services via Docker SDK, falling back to shell commands."""

import asyncio
from typing import Tuple

from ..config import ServiceConfig, get_settings
from .docker_client import get_client


def _container_name(service: ServiceConfig) -> str:
    return service.container_name or service.id


async def _run_command(command: str) -> Tuple[bool, str]:
    settings = get_settings()
    try:
        proc = await asyncio.create_subprocess_shell(
            command,
            cwd=settings.compose_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        stdout, _ = await proc.communicate()
        out = stdout.decode("utf-8", errors="replace").strip()
        return proc.returncode == 0, out
    except Exception as exc:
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
        except Exception:
            pass  # Container may not exist yet — fall back to compose up.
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
        except Exception:
            pass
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
        except Exception:
            pass
    if service.restart_command:
        return await _run_command(service.restart_command)
    ok_stop, _ = await stop_service(service)
    ok_start, msg = await start_service(service)
    return (ok_stop and ok_start), msg
