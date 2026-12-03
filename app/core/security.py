"""Admin panel login tokens (HMAC-signed, no extra dependencies)."""

import base64
import hashlib
import hmac
import json
import time

from fastapi import Header, HTTPException, status

from app.core.config import settings


def _sign(payload: bytes) -> str:
    return hmac.new(settings.ADMIN_SESSION_SECRET.encode(), payload, hashlib.sha256).hexdigest()


def create_token(username: str) -> str:
    exp = int(time.time()) + settings.ADMIN_TOKEN_EXPIRE_DAYS * 86400
    payload = base64.urlsafe_b64encode(json.dumps({"u": username, "exp": exp}).encode())
    return f"{payload.decode()}.{_sign(payload)}"


def verify_token(token: str) -> str | None:
    try:
        payload_b64, signature = token.rsplit(".", 1)
    except ValueError:
        return None
    if not hmac.compare_digest(_sign(payload_b64.encode()), signature):
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(payload_b64.encode()))
    except ValueError:
        return None
    if int(data.get("exp", 0)) < time.time():
        return None
    return str(data.get("u"))


def check_credentials(username: str, password: str) -> bool:
    if settings.is_production and settings.ADMIN_PASSWORD == "admin123":
        return False  # refuse the default password in production
    return hmac.compare_digest(username, settings.ADMIN_USERNAME) and hmac.compare_digest(
        password, settings.ADMIN_PASSWORD
    )


async def require_admin(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login required")
    user = verify_token(authorization.removeprefix("Bearer ").strip())
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired")
    return user
