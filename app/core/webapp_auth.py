"""Telegram Mini App authentication: validate the signed initData string the client sends.

Algorithm (core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app):
secret = HMAC_SHA256(key="WebAppData", msg=bot_token); hash = hex(HMAC_SHA256(key=secret, msg=data_check_string)),
where data_check_string is every field except `hash`, sorted by key, as "key=value" lines joined by "\n".
"""

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl

from fastapi import Header, HTTPException, status

from app.core.config import settings

DEV_USER_ID = 1  # used only outside production when no bot token is configured (local browser testing)


@dataclass
class WebAppUser:
    id: int
    first_name: str = ""
    last_name: str = ""
    username: str | None = None
    language_code: str | None = None

    @property
    def full_name(self) -> str:
        return " ".join(x for x in (self.first_name, self.last_name) if x).strip()


def sign_init_data(fields: dict[str, str], bot_token: str) -> str:
    """Hash for a set of initData fields. Used for validation and by tests to build valid initData."""
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()) if k != "hash")
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    return hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()


def parse_init_data(init_data: str, bot_token: str, max_age: int) -> WebAppUser | None:
    """Return the user if the initData signature is valid and fresh, otherwise None."""
    try:
        fields = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=True))
    except ValueError:
        return None
    received = fields.pop("hash", "")
    if not received or not hmac.compare_digest(sign_init_data(fields, bot_token), received):
        return None
    try:
        auth_date = int(fields.get("auth_date", "0"))
        raw_user = json.loads(fields.get("user", "{}"))
    except ValueError:
        return None
    if max_age and time.time() - auth_date > max_age:
        return None
    if not isinstance(raw_user, dict) or not isinstance(raw_user.get("id"), int):
        return None
    return WebAppUser(
        id=raw_user["id"],
        first_name=str(raw_user.get("first_name") or ""),
        last_name=str(raw_user.get("last_name") or ""),
        username=raw_user.get("username"),
        language_code=raw_user.get("language_code"),
    )


async def require_webapp_user(
    init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data"),
) -> WebAppUser:
    if settings.BOT_TOKEN:
        user = parse_init_data(init_data or "", settings.BOT_TOKEN, settings.WEBAPP_INIT_DATA_TTL)
        if user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Telegram orqali oching")
        return user
    if settings.is_production:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "BOT_TOKEN is not configured")
    # Local development without a bot: let the page work in an ordinary browser.
    return WebAppUser(id=DEV_USER_ID, first_name="Test", username="dev")
