"""Read logs from a Docker container, falling back to the configured shell command."""

import asyncio
import logging
from collections import deque
from typing import AsyncGenerator, List

from ..config import ServiceConfig
from .docker_client import get_client

logger = logging.getLogger(__name__)


def _classify(line: str) -> str:
    upper = line.upper()
    if "CRITICAL" in upper or "ERROR" in upper or "TRACEBACK" in upper or "EXCEPTION" in upper:
        return "error"
    if "WARN" in upper:
        return "warning"
    if "INFO" in upper or "DEBUG" in upper:
        return "info"
    return "default"


def classify_lines(lines: List[str]) -> List[dict]:
    return [{"text": ln, "level": _classify(ln)} for ln in lines]


def _container_name(service: ServiceConfig) -> str:
    return service.container_name or service.id


async def read_logs(service: ServiceConfig, tail: int = 200) -> List[str]:
    client = get_client()
    if client is not None:
        try:
            container = await asyncio.to_thread(
                client.containers.get, _container_name(service)
            )
            raw = await asyncio.to_thread(container.logs, tail=tail)
            text = raw.decode("utf-8", errors="replace")
            return [ln for ln in text.splitlines() if ln.strip()]
        except Exception as exc:
            logger.warning("Could not read Docker logs for %s: %s", service.id, exc)
            return [f"[orchestrator] could not read docker logs: {type(exc).__name__}"]

    # Fallback: run the configured log command.
    try:
        proc = await asyncio.create_subprocess_shell(
            service.log_command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        stdout, _ = await proc.communicate()
        text = stdout.decode("utf-8", errors="replace")
        return [ln for ln in text.splitlines() if ln.strip()][-tail:]
    except Exception as exc:
        logger.warning("Log command failed for %s: %s", service.id, exc)
        return [f"[orchestrator] log command failed: {type(exc).__name__}"]


async def stream_logs(
    service: ServiceConfig,
) -> AsyncGenerator[str, None]:
    """Yield log lines as they are produced (used by the SSE endpoint)."""
    client = get_client()
    if client is not None:
        try:
            container = await asyncio.to_thread(
                client.containers.get, _container_name(service)
            )
            stream = await asyncio.to_thread(
                container.logs, stream=True, follow=True, tail=50
            )

            def _next(it):
                try:
                    return next(it)
                except StopIteration:
                    return None

            iterator = iter(stream)
            while True:
                chunk = await asyncio.to_thread(_next, iterator)
                if chunk is None:
                    break
                for line in chunk.decode("utf-8", errors="replace").splitlines():
                    if line.strip():
                        yield line
            return
        except Exception as exc:
            logger.warning("Could not stream Docker logs for %s: %s", service.id, exc)
            yield f"[orchestrator] could not stream docker logs: {type(exc).__name__}"
            return

    # Fallback: tail the configured log command on an interval.
    # deque(maxlen) automatically evicts oldest entries, preventing unbounded growth.
    seen: deque[str] = deque(maxlen=500)
    while True:
        lines = await read_logs(service, tail=50)
        for ln in lines:
            if ln not in seen:
                seen.append(ln)
                yield ln
        await asyncio.sleep(3)
