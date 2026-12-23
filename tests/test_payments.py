import json

import httpx
import pytest

from app.core.config import settings
from app.db.models import Customer, Payment
from app.db.session import SessionLocal
from app.services import catalog, notify, orders, payments
from app.services.tolovapi import TolovApiClient


class FakeTolov:
    """In-memory TolovAPI: amounts already reserved answer 409 amount_busy, like the real service."""

    def __init__(self) -> None:
        self.busy: set[int] = set()
        self.status: dict[str, dict] = {}
        self.calls: list[tuple[str, dict]] = []
        self.n = 0

    def handler(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Shop-Key"] == "key"
        path = request.url.path.rsplit("/api/", 1)[1]
        body = json.loads(request.content) if request.content else dict(request.url.params)
        self.calls.append((path, body))
        if path == "payment/create":
            amount = body["amount"]
            if amount in self.busy:
                return httpx.Response(409, json={"ok": False, "error_code": "amount_busy", "suggested_amount": amount + 1})
            self.n += 1
            pid = f"p_{self.n}"
            self.status[pid] = {"status": "pending", "amount": amount, "order_id": body.get("order_id"), "test": False}
            return httpx.Response(200, json={"ok": True, "payment_id": pid, "amount": amount,
                                             "card_number": "9860 0000 1111 2222", "expires_at": "2099-01-01T00:05:00Z"})
        if path == "payment/status":
            return httpx.Response(200, json={"ok": True, **self.status[body["payment_id"]]})
        if path == "payment/cancel":
            self.status[body["payment_id"]]["status"] = "cancel"
            return httpx.Response(200, json={"ok": True})
        return httpx.Response(404)


@pytest.fixture
def fake(monkeypatch):
    fake = FakeTolov()
    client = TolovApiClient(transport=httpx.MockTransport(fake.handler))
    monkeypatch.setattr(settings, "TOLOVAPI_SHOP_ID", 42)
    monkeypatch.setattr(settings, "TOLOVAPI_KEY", "key")
    monkeypatch.setattr(payments, "tolovapi", client)
    sent: list[str] = []

    async def to_customer(customer, text):
        sent.append(text)
        return True

    async def to_admins(text, markup=None):
        sent.append("ADMIN:" + text)

    monkeypatch.setattr(payments.customer_notify, "send_text", to_customer)
    monkeypatch.setattr(notify, "send_to_admins", to_admins)
    fake.sent = sent
    return fake


async def make_order(session, payment_method="card"):
    customer = Customer(platform="telegram", telegram_id=555, language="uz")
    session.add(customer)
    await session.commit()
    book = next(b for b in await catalog.list_books(session) if b.in_stock)
    draft = orders.OrderDraft("Ali", "+998901234567", "pickup", "", payment_method)
    return await orders.create_order(session, customer, [(book, 1)], draft, "telegram")


async def test_disabled_without_keys(session, monkeypatch):
    monkeypatch.setattr(settings, "TOLOVAPI_KEY", "")
    order = await make_order(session)
    assert await payments.start_payment(session, order) is None


async def test_cash_orders_get_no_payment(session, fake):
    order = await make_order(session, payment_method="cash")
    assert await payments.start_payment(session, order) is None
    assert fake.calls == []


async def test_create_retries_busy_amount_and_paid_confirms_order(session, fake):
    order = await make_order(session)
    fake.busy = {order.total, order.total + 1}
    payment = await payments.start_payment(session, order)
    assert payment is not None and payment.amount == order.total + 2
    assert fake.calls[-1][1] == {"shop_id": 42, "amount": order.total + 2, "order_id": str(order.id)}
    text = payments.payment_text(payment, order, "uz")
    assert "9860 0000 1111 2222" in text and "ko'p" in text  # warns that the amount is above the order total

    await payments.poll_once()  # still pending: nothing changes
    async with SessionLocal() as s:
        assert (await orders.get_order(s, order.id)).is_paid is False

    fake.status[payment.payment_id]["status"] = "paid"
    await payments.poll_once()
    async with SessionLocal() as s:
        fresh = await orders.get_order(s, order.id)
        assert fresh.is_paid is True and fresh.status == "confirmed"
        assert (await s.get(Payment, payment.id)).status == "paid"
    assert any("To'lov qabul qilindi" in m for m in fake.sent)
    assert any(m.startswith("ADMIN:💰") for m in fake.sent)

    fake.sent.clear()
    await payments.poll_once()  # paid payments are not polled or announced again
    assert fake.sent == []


async def test_new_payment_cancels_previous_reservation(session, fake):
    order = await make_order(session)
    first = await payments.start_payment(session, order)
    second = await payments.start_payment(session, order)
    assert fake.status[first.payment_id]["status"] == "cancel"
    async with SessionLocal() as s:
        assert (await s.get(Payment, first.id)).status == "cancel"
        assert (await payments.latest_payment(s, order.id)).id == second.id


async def test_expired_payment_is_marked_cancelled(session, fake, monkeypatch):
    told = []

    async def fake_send(chat_id, text, reply_markup=None):
        told.append((chat_id, text, reply_markup))

    monkeypatch.setattr(settings, "BOT_TOKEN", "123:abc")
    monkeypatch.setattr(payments.bot, "send_message", fake_send)
    order = await make_order(session)
    payment = await payments.start_payment(session, order)
    fake.status[payment.payment_id]["status"] = "cancel"
    await payments.poll_once()
    async with SessionLocal() as s:
        assert (await s.get(Payment, payment.id)).status == "cancel"
        assert (await orders.get_order(s, order.id)).is_paid is False
    assert told and told[0][0] == 555 and "repay:" in told[0][2].inline_keyboard[0][0].callback_data


async def test_test_payment_not_fulfilled_in_production(session, fake, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    order = await make_order(session)
    payment = await payments.start_payment(session, order)
    fake.status[payment.payment_id].update(status="paid", test=True)
    await payments.poll_once()
    async with SessionLocal() as s:
        assert (await orders.get_order(s, order.id)).is_paid is False
        assert (await s.get(Payment, payment.id)).is_test is True
    assert any("Sinov" in m for m in fake.sent)


async def test_cancelling_order_releases_reservation(session, fake):
    order = await make_order(session)
    payment = await payments.start_payment(session, order)
    await orders.set_status(session, order.id, "cancelled")
    assert fake.status[payment.payment_id]["status"] == "cancel"
    async with SessionLocal() as s:
        assert (await s.get(Payment, payment.id)).status == "cancel"
    assert await payments.start_payment(session, await orders.get_order(session, order.id)) is None  # cancelled order


async def test_money_for_cancelled_order_is_not_confirmed(session, fake):
    order = await make_order(session)
    payment = await payments.start_payment(session, order)
    fake.status[payment.payment_id]["status"] = "paid"
    order.status = "cancelled"  # cancelled while the customer was already paying
    await session.commit()
    await payments.poll_once()
    async with SessionLocal() as s:
        fresh = await orders.get_order(s, order.id)
        assert fresh.is_paid is False and fresh.status == "cancelled"
    assert not any("To'lov qabul qilindi" in m for m in fake.sent)
    assert any(m.startswith("ADMIN:⚠️") and "qaytaring" in m for m in fake.sent)


async def test_expired_payment_alerts_admins(session, fake):
    order = await make_order(session)
    payment = await payments.start_payment(session, order)
    fake.status[payment.payment_id]["status"] = "cancel"
    await payments.poll_once()
    assert any(m.startswith("ADMIN:⌛") and f"#{order.id}" in m for m in fake.sent)


async def test_instagram_expired_payment_gets_text(session, fake):
    customer = Customer(platform="instagram", instagram_id="ig1", language="uz")
    session.add(customer)
    await session.commit()
    book = next(b for b in await catalog.list_books(session) if b.in_stock)
    order = await orders.create_order(
        session, customer, [(book, 1)], orders.OrderDraft("Vali", "+998901112233", "pickup", "", "card"), "instagram"
    )
    payment = await payments.start_payment(session, order)
    fake.status[payment.payment_id]["status"] = "cancel"
    await payments.poll_once()
    assert any("to'lov vaqti tugadi" in m for m in fake.sent if not m.startswith("ADMIN:"))


async def test_latest_payments_picks_newest(session, fake):
    order = await make_order(session)
    await payments.start_payment(session, order)
    second = await payments.start_payment(session, order)
    assert (await payments.latest_payments(session, [order.id]))[order.id].id == second.id
    assert await payments.latest_payments(session, []) == {}


async def test_api_error_falls_back_to_manual(session, fake):
    def broken(request):
        return httpx.Response(403, json={"ok": False, "error_code": "unauthorized", "error": "Noto'g'ri shop_id yoki shop_key"})

    order = await make_order(session)
    client = TolovApiClient(transport=httpx.MockTransport(broken))
    assert await payments.start_payment(session, order, client=client) is None


# --- status vs payment: confirming an order must not mark it paid -------------------------


async def test_admin_confirm_before_payment_keeps_order_unpaid_and_payable(session, fake):
    order = await make_order(session)
    payment = await payments.start_payment(session, order)
    assert payment is not None
    async with SessionLocal() as s:
        for st in ("confirmed", "shipped", "delivered"):
            confirmed = await orders.set_status(s, order.id, st)
            assert confirmed.is_paid is False, st
    # the reservation is still checked, and the money still marks the order paid when it arrives
    fake.status[payment.payment_id]["status"] = "paid"
    await payments.poll_once()
    async with SessionLocal() as s:
        assert (await orders.get_order(s, order.id)).is_paid is True


async def test_repay_still_possible_after_admin_confirmed(session, fake):
    order = await make_order(session)
    first = await payments.start_payment(session, order)
    fake.status[first.payment_id]["status"] = "cancel"  # reservation expired, customer did not pay
    await payments.poll_once()
    async with SessionLocal() as s:
        await orders.set_status(s, order.id, "confirmed")
        again = await payments.start_payment(s, await orders.get_order(s, order.id))
    assert again is not None and again.payment_id != first.payment_id


async def test_manual_mark_paid_releases_pending_reservation(session, fake):
    order = await make_order(session)
    payment = await payments.start_payment(session, order)
    async with SessionLocal() as s:
        paid = await payments.mark_paid_manually(s, order.id)
        assert paid.is_paid is True and paid.status == "confirmed"
        assert (await s.get(Payment, payment.id)).status == "cancel"
    assert ("payment/cancel", {"shop_id": 42, "payment_id": payment.payment_id}) in fake.calls
    assert any("To'lov qabul qilindi" in m for m in fake.sent)


async def test_manual_mark_paid_refuses_cancelled_order(session, fake):
    order = await make_order(session)
    async with SessionLocal() as s:
        await orders.set_status(s, order.id, "cancelled")
        with pytest.raises(orders.OrderError):
            await payments.mark_paid_manually(s, order.id)


async def test_cash_order_paid_on_delivery_only(session, fake):
    order = await make_order(session, payment_method="cash")
    async with SessionLocal() as s:
        assert (await orders.set_status(s, order.id, "confirmed")).is_paid is False
        assert (await orders.set_status(s, order.id, "delivered")).is_paid is True
