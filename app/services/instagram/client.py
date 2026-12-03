"""Instagram Messaging via Meta Graph API.

Token type decides the host: Instagram Login tokens ("IG...") live on graph.instagram.com,
Facebook Page tokens ("EAA...") on graph.facebook.com.
"""

import hashlib
import hmac
import logging
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

FACEBOOK_GRAPH = "https://graph.facebook.com"
INSTAGRAM_GRAPH = "https://graph.instagram.com"
MAX_TEXT = 990  # Instagram limit is 1000 characters per message


def graph_host(token: str) -> str:
    return INSTAGRAM_GRAPH if token.strip().startswith("IG") else FACEBOOK_GRAPH


def verify_signature(raw_body: bytes, header: str | None, app_secret: str) -> bool:
    """Check Meta's X-Hub-Signature-256 header (constant-time)."""
    if not header or not app_secret or not header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header, expected)


def split_text(text: str, limit: int = MAX_TEXT) -> list[str]:
    chunks: list[str] = []
    rest = text.strip()
    while len(rest) > limit:
        cut = rest.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = rest.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(rest[:cut].strip())
        rest = rest[cut:].strip()
    if rest:
        chunks.append(rest)
    return chunks


class InstagramClient:
    def __init__(self) -> None:
        self.sent_ids: set[str] = set()  # message ids we sent, to tell our echoes from a human operator's

    @property
    def configured(self) -> bool:
        return bool(settings.INSTAGRAM_ACCESS_TOKEN)

    def _url(self, path: str) -> str:
        token = settings.INSTAGRAM_ACCESS_TOKEN
        return f"{graph_host(token)}/{settings.INSTAGRAM_GRAPH_API_VERSION}/{path.lstrip('/')}"

    def _messages_path(self) -> str:
        return f"{settings.INSTAGRAM_ACCOUNT_ID or 'me'}/messages"

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        if not self.configured:
            logger.info("Instagram not configured; would send %s", payload)
            return None
        headers = {"Authorization": f"Bearer {settings.INSTAGRAM_ACCESS_TOKEN}"}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(self._url(path), json=payload, headers=headers)
        except httpx.HTTPError as exc:
            logger.error("Instagram request failed: %s", exc)
            return None
        if resp.status_code not in (200, 201):
            logger.error("Instagram API %s: %s", resp.status_code, resp.text[:500])
            return None
        data: dict[str, Any] = resp.json()
        if data.get("message_id"):
            self.sent_ids.add(str(data["message_id"]))
            if len(self.sent_ids) > 5000:
                self.sent_ids.clear()
        return data

    async def send_text(self, recipient_id: str, text: str) -> bool:
        ok = True
        for chunk in split_text(text):
            result = await self._post(
                self._messages_path(), {"recipient": {"id": recipient_id}, "message": {"text": chunk}}
            )
            ok = ok and result is not None
        return ok

    async def send_image(self, recipient_id: str, url: str) -> bool:
        payload = {
            "recipient": {"id": recipient_id},
            "message": {"attachment": {"type": "image", "payload": {"url": url}}},
        }
        return await self._post(self._messages_path(), payload) is not None

    async def private_reply_to_comment(self, comment_id: str, text: str) -> bool:
        payload = {"recipient": {"comment_id": comment_id}, "message": {"text": split_text(text)[0]}}
        return await self._post(self._messages_path(), payload) is not None

    async def account_info(self) -> dict[str, Any]:
        """Used by the health endpoint to check the token works."""
        if not self.configured:
            return {"configured": False}
        params = {"fields": "id,username" if graph_host(settings.INSTAGRAM_ACCESS_TOKEN) == INSTAGRAM_GRAPH else "id,name"}
        headers = {"Authorization": f"Bearer {settings.INSTAGRAM_ACCESS_TOKEN}"}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(self._url("me"), params=params, headers=headers)
            return {"configured": True, "status": resp.status_code, "body": resp.json()}
        except Exception as exc:  # noqa: BLE001
            return {"configured": True, "error": str(exc)}


instagram = InstagramClient()
