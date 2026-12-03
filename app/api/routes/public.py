"""Public endpoints: health, admin login, Instagram webhook."""

import asyncio
import json
import logging
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query, Request, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from app.core.config import settings
from app.core.security import check_credentials, create_token
from app.services.instagram import handler
from app.services.instagram.client import instagram, verify_signature

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")
_background: set[asyncio.Task[None]] = set()


@router.get("/health")
async def health() -> dict[str, Any]:
    return {"ok": True}


@router.get("/health/instagram")
async def health_instagram() -> dict[str, Any]:
    return {
        "app_secret_set": bool(settings.INSTAGRAM_APP_SECRET),
        "verify_token_set": bool(settings.INSTAGRAM_VERIFY_TOKEN),
        "account": await instagram.account_info(),
    }


class LoginIn(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
async def login(payload: LoginIn) -> dict[str, str]:
    if not check_credentials(payload.username, payload.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login yoki parol noto'g'ri")
    return {"token": create_token(payload.username)}


@router.get("/instagram/webhook", response_class=PlainTextResponse)
async def instagram_verify(
    mode: str | None = Query(default=None, alias="hub.mode"),
    token: str | None = Query(default=None, alias="hub.verify_token"),
    challenge: str | None = Query(default=None, alias="hub.challenge"),
) -> PlainTextResponse:
    if mode == "subscribe" and token and token == settings.INSTAGRAM_VERIFY_TOKEN and challenge:
        return PlainTextResponse(challenge)
    return PlainTextResponse("Forbidden", status_code=403)


@router.post("/instagram/webhook")
async def instagram_events(
    request: Request,
    signature: str | None = Header(default=None, alias="X-Hub-Signature-256"),
) -> dict[str, str]:
    raw = await request.body()
    if settings.INSTAGRAM_APP_SECRET:
        if not verify_signature(raw, signature, settings.INSTAGRAM_APP_SECRET):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid signature")
    elif settings.is_production:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "INSTAGRAM_APP_SECRET is not configured")
    try:
        body = json.loads(raw)
    except ValueError:
        return {"status": "ignored"}
    # Answer Meta immediately; it retries slow webhooks. Process in the background.
    task = asyncio.create_task(handler.handle_webhook(body))
    _background.add(task)
    task.add_done_callback(_background.discard)
    return {"status": "ok"}
