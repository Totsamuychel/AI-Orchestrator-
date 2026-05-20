import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..auth import require_session
from ..config import get_service, get_services
from ..database import db_session, get_db
from ..models import ServiceStatus
from ..services.env_manager import read_env, write_env
from ..services.health_checker import check_service
from ..services.log_reader import classify_lines, read_logs, stream_logs
from ..services.process_manager import (
    restart_service,
    start_service,
    stop_service,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/services", tags=["services"])


def _record_status(service_id: str, status: str, detail: str) -> None:
    # Truncate detail to avoid storing oversized strings from log excerpts.
    safe_detail = detail[:500] if detail else ""
    try:
        with db_session() as db:
            db.add(ServiceStatus(service_id=service_id, status=status, detail=safe_detail))
    except Exception:
        logger.exception("Failed to record status for service %s", service_id)


async def build_status_payload() -> List[dict]:
    """Health-check every service concurrently; persist + return results."""
    services = get_services()
    results = await asyncio.gather(*(check_service(s) for s in services))
    payload: List[dict] = []
    for svc, res in zip(services, results):
        _record_status(svc.id, res.status, res.detail)
        payload.append(
            {
                "id": svc.id,
                "name": svc.name,
                "icon": svc.icon,
                "repo_url": svc.repo_url,
                "external_url": svc.external_url,
                "status": res.status,
                "detail": res.detail,
                "last_log": res.last_log,
                "checked_at": datetime.now(timezone.utc).isoformat(),
            }
        )
    return payload


@router.get("")
async def list_services(_: str = Depends(require_session)):
    return await build_status_payload()


@router.get("/{service_id}/status")
async def service_status(service_id: str, _: str = Depends(require_session)):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    res = await check_service(svc)
    _record_status(svc.id, res.status, res.detail)
    return {
        "id": svc.id,
        "name": svc.name,
        "icon": svc.icon,
        "repo_url": svc.repo_url,
        "external_url": svc.external_url,
        "status": res.status,
        "detail": res.detail,
        "last_log": res.last_log,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/{service_id}/start")
async def start(service_id: str, _: str = Depends(require_session)):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    ok, msg = await start_service(svc)
    return {"ok": ok, "message": msg}


@router.post("/{service_id}/stop")
async def stop(service_id: str, _: str = Depends(require_session)):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    ok, msg = await stop_service(svc)
    return {"ok": ok, "message": msg}


@router.post("/{service_id}/restart")
async def restart(service_id: str, _: str = Depends(require_session)):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    ok, msg = await restart_service(svc)
    return {"ok": ok, "message": msg}


@router.get("/{service_id}/logs")
async def logs(
    service_id: str,
    tail: int = Query(default=200, ge=1, le=5000),
    _: str = Depends(require_session),
):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    lines = await read_logs(svc, tail=tail)
    return {"service_id": service_id, "lines": classify_lines(lines)}


@router.get("/{service_id}/logs/stream")
async def logs_stream(service_id: str, _: str = Depends(require_session)):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")

    async def event_gen():
        try:
            async for line in stream_logs(svc):
                payload = json.dumps(classify_lines([line])[0])
                yield f"data: {payload}\n\n"
        except asyncio.CancelledError:
            return

    return StreamingResponse(event_gen(), media_type="text/event-stream")


class ConfigUpdate(BaseModel):
    values: Dict[str, str]


@router.get("/{service_id}/config")
async def get_config(service_id: str, _: str = Depends(require_session)):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    return {"service_id": service_id, "env": read_env(svc)}


@router.put("/{service_id}/config")
async def put_config(
    service_id: str, body: ConfigUpdate, _: str = Depends(require_session)
):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    ok = write_env(svc, body.values)
    if not ok:
        raise HTTPException(status_code=400, detail="No env_file configured")
    return {"ok": True, "env": read_env(svc)}


@router.get("/{service_id}/history")
async def history(
    service_id: str,
    hours: int = Query(default=24, ge=1, le=168),
    limit: int = Query(default=500, ge=1, le=2000),
    db: Session = Depends(get_db),
    _: str = Depends(require_session),
):
    svc = get_service(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Service not found")
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours)
    rows = (
        db.query(ServiceStatus)
        .filter(
            ServiceStatus.service_id == service_id,
            ServiceStatus.checked_at >= since,
        )
        .order_by(ServiceStatus.checked_at.asc())
        .limit(limit)
        .all()
    )
    return {
        "service_id": service_id,
        "points": [
            {
                "status": r.status,
                "up": 1 if r.status == "running" else 0,
                "checked_at": r.checked_at.isoformat(),
            }
            for r in rows
        ],
    }
