"""Read and write a service's .env file with secret masking.

Secrets (keys containing TOKEN/PASSWORD/SECRET/KEY/API) are returned
masked as ``***``. On write, a value still equal to the mask is left
untouched so the UI never has to know the real secret.
"""

from pathlib import Path
from typing import Dict, List

from ..config import PROJECT_ROOT, ServiceConfig

MASK = "***"
SECRET_HINTS = ("TOKEN", "PASSWORD", "SECRET", "KEY", "API", "PASS")


def _strip_quotes(value: str) -> str:
    """Remove surrounding single or double quotes from a .env value."""
    v = value.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
        return v[1:-1]
    return v


def _is_secret(key: str) -> bool:
    upper = key.upper()
    return any(hint in upper for hint in SECRET_HINTS)


def _resolve(service: ServiceConfig) -> Path | None:
    if not service.env_file:
        return None
    p = Path(service.env_file)
    if not p.is_absolute():
        # Paths are relative to the project root (orchestrator-hub/),
        # matching docker-compose path semantics (e.g. ../threads_bot/.env).
        p = (PROJECT_ROOT / p).resolve()
    return p


def read_env(service: ServiceConfig) -> List[Dict[str, str]]:
    path = _resolve(service)
    if path is None or not path.exists():
        return []
    entries: List[Dict[str, str]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        secret = _is_secret(key)
        entries.append(
            {
                "key": key,
                "value": MASK if secret else _strip_quotes(value),
                "secret": secret,
            }
        )
    return entries


def write_env(service: ServiceConfig, updates: Dict[str, str]) -> bool:
    path = _resolve(service)
    if path is None:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)

    existing: Dict[str, str] = {}
    order: List[str] = []
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            existing[k.strip()] = _strip_quotes(v)
            order.append(k.strip())

    for key, value in updates.items():
        # Skip unchanged masked secrets so we never overwrite with "***".
        if value == MASK and key in existing:
            continue
        if key not in existing:
            order.append(key)
        existing[key] = value

    lines = [f"{k}={existing[k]}" for k in order]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True
