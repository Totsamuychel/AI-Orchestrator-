from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)

from .database import Base


class ServiceStatus(Base):
    """A point-in-time health sample for a service (used for the uptime chart)."""

    __tablename__ = "service_status"

    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(String, index=True, nullable=False)
    status = Column(String, nullable=False)  # running | stopped | error | unknown
    detail = Column(Text, default="")
    checked_at = Column(DateTime, default=_utcnow, index=True)


class LogEntry(Base):
    """Persisted log line snapshots, kept for history/auditing."""

    __tablename__ = "log_entry"

    id = Column(Integer, primary_key=True, index=True)
    service_id = Column(String, index=True, nullable=False)
    line = Column(Text, nullable=False)
    level = Column(String, default="info")
    created_at = Column(DateTime, default=_utcnow, index=True)
