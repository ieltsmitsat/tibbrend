"""TolovAPI client (https://tolovapi.uz/api/openapi.json): create, check and cancel card payments.

The service watches the shop's HUMO/UZCARD card and marks a payment `paid` when exactly `amount` arrives.
An amount is reserved for 5 minutes; if another payment holds it, create returns 409 `amount_busy` with
`suggested_amount` (usually +1 so'm), which is retried automatically.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class TolovApiError(Exception):
    def __init__(self, message: str, code: str = "", status: int = 0, data: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.data = data or {}


@dataclass
class CreatedPayment:
    payment_id: str
    amount: int
    card_number: str
    expires_at: datetime | None


@dataclass
class PaymentStatus:
    status: str  # pending | paid | cancel
    amount: int
    order_id: str
    test: bool
    reason: str = ""


def _parse_time(value: Any) -> datetime | None:
    """expires_at as naive UTC (the DB stores naive UTC). Accepts ISO strings or unix seconds."""
    if value in (None, ""):
        return None
    try:
        if isinstance(value, int | float):
            return datetime.fromtimestamp(value, UTC).replace(tzinfo=None)
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.astimezone(UTC).replace(tzinfo=None) if parsed.tzinfo else parsed
    except (ValueError, OSError):
        return None


class TolovApiClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._transport = transport  # tests inject httpx.MockTransport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=settings.TOLOVAPI_URL.rstrip("/") + "/",
            headers={"X-Shop-Key": settings.TOLOVAPI_KEY},
            timeout=15,
            transport=self._transport,
        )

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        async with self._client() as client:
            try:
                resp = await client.request(method, path, **kwargs)
            except httpx.HTTPError as exc:
                raise TolovApiError(f"network: {exc}", "network") from exc
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        if resp.status_code >= 400 or data.get("ok") is False:
            raise TolovApiError(str(data.get("error") or resp.text[:200]), str(data.get("error_code") or ""), resp.status_code, data)
        return data

    async def create(self, amount: int, order_id: str) -> CreatedPayment:
        data = await self._request(
            "POST", "payment/create", json={"shop_id": settings.TOLOVAPI_SHOP_ID, "amount": amount, "order_id": order_id}
        )
        return CreatedPayment(
            payment_id=str(data["payment_id"]),
            amount=int(data.get("amount") or amount),
            card_number=str(data.get("card_number") or ""),
            expires_at=_parse_time(data.get("expires_at")),
        )

    async def status(self, payment_id: str) -> PaymentStatus:
        data = await self._request(
            "GET", "payment/status", params={"shop_id": settings.TOLOVAPI_SHOP_ID, "payment_id": payment_id}
        )
        return PaymentStatus(
            status=str(data.get("status") or "pending"),
            amount=int(data.get("amount") or 0),
            order_id=str(data.get("order_id") or ""),
            test=bool(data.get("test")),
            reason=str(data.get("reason") or ""),
        )

    async def cancel(self, payment_id: str) -> None:
        await self._request("POST", "payment/cancel", json={"shop_id": settings.TOLOVAPI_SHOP_ID, "payment_id": payment_id})


tolovapi = TolovApiClient()
