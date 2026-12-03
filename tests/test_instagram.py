import asyncio
import hashlib
import hmac
import json

import pytest
from sqlalchemy import select

from app.db.models import Book, ChatMessage, Order
from app.services.ai.sales_agent import SalesAgent
from app.services.instagram import handler
from app.services.instagram.client import graph_host, instagram, split_text, verify_signature
from app.services.state import state


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)
        self.prompts = []

    async def generate_json(self, system, prompt, temperature=0.4):
        self.prompts.append(prompt)
        return self.responses.pop(0)


@pytest.fixture
def sent(monkeypatch):
    out = []

    async def send_text(rid, text):
        out.append(("text", rid, text))
        return True

    async def send_image(rid, url):
        out.append(("image", rid, url))
        return True

    monkeypatch.setattr(instagram, "send_text", send_text)
    monkeypatch.setattr(instagram, "send_image", send_image)
    return out


def dm(sender, text, mid="m1", echo=False):
    msg = {"mid": mid, "text": text}
    if echo:
        msg["is_echo"] = True
    s, r = ("PAGE", sender) if echo else (sender, "PAGE")
    return {"object": "instagram", "entry": [{"messaging": [{"sender": {"id": s}, "recipient": {"id": r}, "message": msg}]}]}


def test_signature_and_helpers():
    body = b'{"a":1}'
    sig = "sha256=" + hmac.new(b"sec", body, hashlib.sha256).hexdigest()
    assert verify_signature(body, sig, "sec")
    assert not verify_signature(body, sig, "other")
    assert not verify_signature(body, None, "sec")
    assert graph_host("IGAAx") == "https://graph.instagram.com"
    assert graph_host("EAAB") == "https://graph.facebook.com"
    parts = split_text("so'z " * 400)
    assert len(parts) > 1 and all(len(p) <= 990 for p in parts)


async def test_burst_of_messages_gets_one_ai_reply(monkeypatch, sent, session):
    llm = FakeLLM([{"reply": "Ha, bor! 79 000 so'm", "book_ids": [4]}])
    monkeypatch.setattr(handler, "agent", SalesAgent(llm))  # type: ignore[arg-type]
    await handler.handle_webhook(dm("u1", "salom", "a"))
    await handler.handle_webhook(dm("u1", "atom odatlar bormi", "b"))
    await asyncio.sleep(0.2)
    assert len(llm.prompts) == 1 and "salom\natom odatlar bormi" in llm.prompts[0]
    assert sent[0] == ("text", "u1", "Ha, bor! 79 000 so'm")
    roles = [m.role for m in (await session.execute(select(ChatMessage))).scalars()]
    assert roles == ["user", "user", "ai"]


async def test_human_echo_pauses_ai(monkeypatch, sent):
    llm = FakeLLM([])
    monkeypatch.setattr(handler, "agent", SalesAgent(llm))  # type: ignore[arg-type]
    await handler.handle_webhook(dm("u2", "Men operatorman", "human-1", echo=True))
    assert await state.is_ai_paused("ig:u2")
    await handler.handle_webhook(dm("u2", "rahmat"))
    await asyncio.sleep(0.2)
    assert llm.prompts == [] and sent == []
    await state.resume_ai("ig:u2")


async def test_confirmed_order_is_created(monkeypatch, sent, session):
    order = {"items": [{"book_id": 4, "quantity": 1}], "full_name": "Ali", "phone": "+998901234567",
             "delivery_type": "delivery", "address": "Toshkent, Chilonzor 5", "payment_method": "card"}
    llm = FakeLLM([{"reply": "Rahmat!", "order": order}])
    monkeypatch.setattr(handler, "agent", SalesAgent(llm))  # type: ignore[arg-type]
    await handler.handle_webhook(dm("u3", "ha tasdiqlayman"))
    await asyncio.sleep(0.2)
    created = (await session.execute(select(Order))).scalars().all()
    assert len(created) == 1 and created[0].total == 79000 + 25000 and created[0].channel == "instagram"
    assert any("Buyurtmangiz #" in s[2] and "8600" in s[2] for s in sent if s[0] == "text")
    assert (await session.get(Book, 4)).stock == 19

    # a photo afterwards is taken as the payment receipt, without calling the AI
    photo = {"object": "instagram", "entry": [{"messaging": [{"sender": {"id": "u3"}, "recipient": {"id": "PAGE"},
             "message": {"mid": "p", "attachments": [{"type": "image", "payload": {"url": "https://cdn/x.jpg"}}]}}]}]}
    await handler.handle_webhook(photo)
    await session.refresh(created[0])
    assert created[0].receipt_file_id == "https://cdn/x.jpg"
    assert len(llm.prompts) == 1


def test_webhook_json_roundtrip():
    assert json.loads(json.dumps(dm("x", "y")))["object"] == "instagram"
