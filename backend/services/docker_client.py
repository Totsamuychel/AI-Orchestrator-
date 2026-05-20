"""Lazy, fault-tolerant Docker SDK client.

The orchestrator must keep working even when the Docker daemon is
unreachable (e.g. during local frontend development), so every caller
checks `client is None` and falls back to subprocess where possible.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)

try:
    import docker
    from docker import DockerClient
except ImportError:  # pragma: no cover - docker is an optional import path
    docker = None
    DockerClient = None  # type: ignore

_client: Optional["DockerClient"] = None
_initialized = False


def get_client() -> Optional["DockerClient"]:
    global _client, _initialized
    if _initialized:
        return _client
    _initialized = True
    if docker is None:
        _client = None
        return None
    try:
        _client = docker.from_env()
        _client.ping()
    except Exception:
        logger.warning("Docker daemon unavailable; falling back to subprocess commands")
        _client = None
    return _client
