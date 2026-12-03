import hashlib
import hmac

import pytest
from fastapi.testclient import TestClient

from app.api.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def auth(client):
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_admin_requires_login(client):
    assert client.get("/api/admin/books").status_code == 401
    assert client.get("/api/admin/books", headers={"Authorization": "Bearer bad.token"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "admin", "password": "x"}).status_code == 401


def test_books_crud_and_settings(client):
    h = auth(client)
    r = client.post("/api/admin/books", json={"title": "Yangi kitob", "price": 50000, "stock": 3}, headers=h)
    assert r.status_code == 201
    book_id = r.json()["id"]
    assert any(b["title"] == "Yangi kitob" for b in client.get("/api/admin/books", headers=h).json())
    client.delete(f"/api/admin/books/{book_id}", headers=h)
    hidden = [b for b in client.get("/api/admin/books", headers=h).json() if b["id"] == book_id][0]
    assert hidden["is_active"] is False
    s = client.put("/api/admin/settings", json={"shop_name": "Kitobxon", "unknown": "x"}, headers=h).json()
    assert s["shop_name"] == "Kitobxon" and "unknown" not in s
    assert client.get("/api/admin/stats", headers=h).json()["books"] >= 6


def test_instagram_webhook_verification_and_signature(client):
    ok = client.get("/api/instagram/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "kitob_verify_token", "hub.challenge": "42"})
    assert ok.text == "42"
    bad = client.get("/api/instagram/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "no", "hub.challenge": "42"})
    assert bad.status_code == 403
    body = b'{"object": "page"}'
    assert client.post("/api/instagram/webhook", content=body, headers={"X-Hub-Signature-256": "sha256=00"}).status_code == 403
    sig = "sha256=" + hmac.new(b"test_secret", body, hashlib.sha256).hexdigest()
    assert client.post("/api/instagram/webhook", content=body, headers={"X-Hub-Signature-256": sig}).status_code == 200


def test_admin_page_served(client):
    r = client.get("/admin/")
    assert r.status_code == 200 and "Admin panel" in r.text
