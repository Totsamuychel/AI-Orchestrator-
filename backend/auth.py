"""Minimal single-user session auth using a signed cookie."""

from fastapi import Cookie, HTTPException, status
from itsdangerous import BadSignature, URLSafeSerializer

from .config import get_settings

COOKIE_NAME = "orch_session"


def _serializer() -> URLSafeSerializer:
    return URLSafeSerializer(get_settings().secret_key, salt="orch-auth")


def verify_credentials(username: str, password: str) -> bool:
    s = get_settings()
    return username == s.auth_username and password == s.auth_password


def create_session_token(username: str) -> str:
    return _serializer().dumps({"u": username})


def require_session(orch_session: str | None = Cookie(default=None)) -> str:
    if not orch_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated"
        )
    try:
        data = _serializer().loads(orch_session)
    except BadSignature:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session"
        )
    return data.get("u", "")
