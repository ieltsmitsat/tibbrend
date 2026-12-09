import json
import time
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.core import webapp_auth
from app.core.config import settings
from app.core.webapp_auth import parse_init_data, sign_init_data

TOKEN = "123456:TEST-token"


def make_init_data(user_id: int = 777, auth_date: int | None = None, token: str = TOKEN) -> str:
    fields = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "query_id": "AAH",
        "user": json.dumps({"id": user_id, "first_name": "Ali", "last_name": "Valiyev", "username": "ali"}),
    }
    fields["hash"] = sign_init_data(fields, token)
    return urlencode(fields)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def signed(monkeypatch):
    monkeypatch.setattr(settings, "BOT_TOKEN", TOKEN)
    return {"X-Telegram-Init-Data": make_init_data()}


def test_init_data_validation():
    user = parse_init_data(make_init_data(), TOKEN, 3600)
    assert user is not None and user.id == 777 and user.full_name == "Ali Valiyev"
    assert parse_init_data(make_init_data(token="999:other"), TOKEN, 3600) is None  # signed by another bot
    assert parse_init_data(make_init_data(auth_date=int(time.time()) - 7200), TOKEN, 3600) is None  # too old
    tampered = make_init_data().replace("Ali", "Bob")
    assert parse_init_data(tampered, TOKEN, 3600) is None
    assert parse_init_data("garbage", TOKEN, 3600) is None


def test_catalog_is_public(client):
    data = client.get("/api/webapp/catalog").json()
    assert data["shop"]["name"] and data["categories"] and len(data["books"]) >= 6
    assert {"id", "title", "price", "in_stock", "stock"} <= set(data["books"][0])


def test_me_requires_signature_when_bot_configured(client, signed):
    assert client.get("/api/webapp/me").status_code == 401
    assert client.get("/api/webapp/me", headers={"X-Telegram-Init-Data": "hash=bad&user=%7B%7D"}).status_code == 401
    me = client.get("/api/webapp/me", headers=signed).json()
    assert me["full_name"] == "Ali Valiyev" and me["orders"] == []


def test_production_without_token_refuses(client, monkeypatch):
    monkeypatch.setattr(settings, "BOT_TOKEN", "")
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    assert client.get("/api/webapp/me").status_code == 503


def _book(client, in_stock=True):
    return next(b for b in client.get("/api/webapp/catalog").json()["books"] if b["in_stock"] == in_stock)


def test_order_flow_uses_server_prices_and_reserves_stock(client, signed, monkeypatch):
    sent = []

    async def fake_after(*args, **kwargs):
        sent.append(args)

    monkeypatch.setattr("app.api.routes.webapp.after_webapp_order", fake_after)
    book = _book(client)
    body = {
        "items": [{"book_id": book["id"], "quantity": 1}, {"book_id": book["id"], "quantity": 1}],
        "full_name": "Ali Valiyev", "phone": "90 123 45 67", "delivery_type": "delivery",
        "address": "Toshkent, Chilonzor 5", "payment_method": "card",
    }
    r = client.post("/api/webapp/orders", json=body, headers=signed)
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["items"] == [{"book_id": book["id"], "title": book["title"], "price": book["price"], "quantity": 2}]
    assert order["items_total"] == book["price"] * 2
    assert order["total"] == order["items_total"] + order["delivery_price"]
    assert order["card"]["number"]
    assert sent and sent[0][0] == 777
    after = next(b for b in client.get("/api/webapp/catalog").json()["books"] if b["id"] == book["id"])
    assert after["stock"] == book["stock"] - 2
    me = client.get("/api/webapp/me", headers=signed).json()
    assert me["phone"] == "+998901234567" and me["orders"][0]["id"] == order["id"]


def test_order_status_only_for_owner(client, signed, monkeypatch):
    async def fake_after(*args, **kwargs):
        return None

    monkeypatch.setattr("app.api.routes.webapp.after_webapp_order", fake_after)
    book = _book(client)
    body = {"items": [{"book_id": book["id"], "quantity": 1}], "full_name": "Ali", "phone": "+998901234567",
            "delivery_type": "pickup", "payment_method": "card"}
    order = client.post("/api/webapp/orders", json=body, headers=signed).json()
    assert order["payment"] is None and order["card"]  # TolovAPI not configured: manual card flow
    mine = client.get(f"/api/webapp/orders/{order['id']}", headers=signed)
    assert mine.status_code == 200 and mine.json()["id"] == order["id"]
    stranger = {"X-Telegram-Init-Data": make_init_data(user_id=888)}
    assert client.get(f"/api/webapp/orders/{order['id']}", headers=stranger).status_code == 404
    assert client.post(f"/api/webapp/orders/{order['id']}/repay", headers=stranger).status_code == 404


def test_order_with_map_point(client, signed, monkeypatch):
    async def fake_after(*args, **kwargs):
        return None

    pins = []

    async def fake_location(chat_id, latitude, longitude):
        pins.append((chat_id, latitude, longitude))

    monkeypatch.setattr("app.api.routes.webapp.after_webapp_order", fake_after)
    monkeypatch.setattr(settings, "ADMIN_GROUP_ID", -100123)
    monkeypatch.setattr("app.services.notify.bot.send_location", fake_location)
    monkeypatch.setattr("app.services.notify.bot.send_message", lambda *a, **k: _noop())
    book = _book(client)
    body = {"items": [{"book_id": book["id"], "quantity": 1}], "full_name": "Ali", "phone": "+998901234567",
            "delivery_type": "delivery", "address": "", "payment_method": "cash",
            "latitude": 41.2995, "longitude": 69.2401}
    r = client.post("/api/webapp/orders", json=body, headers=signed)
    assert r.status_code == 201, r.text
    assert "maps.google.com/?q=41.299500,69.240100" in r.json()["address"]
    assert pins == [(-100123, 41.2995, 69.2401)]
    me = client.get("/api/webapp/me", headers=signed).json()
    assert me["location"] == [41.2995, 69.2401] and me["address"] == ""

    body.update(address="12-uy, 45-xonadon")
    order = client.post("/api/webapp/orders", json=body, headers=signed).json()
    assert order["address"].startswith("12-uy, 45-xonadon\n📍")
    assert client.get("/api/webapp/me", headers=signed).json()["address"] == "12-uy, 45-xonadon"

    bad = {**body, "latitude": 200}
    assert client.post("/api/webapp/orders", json=bad, headers=signed).status_code == 422


async def _noop():
    return None


def test_find_location():
    from app.services.orders import find_location, location_link

    assert find_location("uy\n" + location_link(41.3, 69.28)) == (41.3, 69.28)
    assert find_location("📍 https://maps.google.com/?q=-33.8,151.2") == (-33.8, 151.2)
    assert find_location("Chilonzor 5") is None


def test_order_validation(client, signed):
    book = _book(client)
    base = {"items": [{"book_id": book["id"], "quantity": 1}], "full_name": "Ali", "phone": "+998901234567",
            "delivery_type": "pickup", "payment_method": "cash"}
    assert client.post("/api/webapp/orders", json={**base, "phone": "123"}, headers=signed).status_code == 422
    assert client.post("/api/webapp/orders", json={**base, "delivery_type": "delivery", "address": ""}, headers=signed).status_code == 422
    assert client.post("/api/webapp/orders", json={**base, "items": []}, headers=signed).status_code == 422
    assert client.post("/api/webapp/orders", json={**base, "items": [{"book_id": 99999, "quantity": 1}]}, headers=signed).status_code == 422
    sold_out = _book(client, in_stock=False)
    r = client.post("/api/webapp/orders", json={**base, "items": [{"book_id": sold_out["id"], "quantity": 1}]}, headers=signed)
    assert r.status_code == 409
    r = client.post("/api/webapp/orders", json={**base, "items": [{"book_id": book["id"], "quantity": book["stock"] + 1}]}, headers=signed)
    assert r.status_code == 409


def test_webapp_page_served(client):
    r = client.get("/app/")
    assert r.status_code == 200 and "telegram-web-app.js" in r.text
    assert client.get("/app/app.js").status_code == 200


def test_dev_user_outside_production(client, monkeypatch):
    monkeypatch.setattr(settings, "BOT_TOKEN", "")
    assert client.get("/api/webapp/me").status_code == 200
    assert webapp_auth.DEV_USER_ID == 1


def test_empty_admin_group_id_is_none():
    from app.core.config import Settings

    assert Settings(ADMIN_GROUP_ID="").ADMIN_GROUP_ID is None
