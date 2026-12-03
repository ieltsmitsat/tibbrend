from app.services import customers
from app.services.ai.llm import LLMError, parse_json
from app.services.ai.sales_agent import SalesAgent


class FakeLLM:
    def __init__(self, response=None, error=False):
        self.response = response or {}
        self.error = error
        self.calls = []

    async def generate_json(self, system, prompt, temperature=0.4):
        self.calls.append((system, prompt))
        if self.error:
            raise LLMError("down")
        return self.response


def test_parse_json_handles_fences_and_noise():
    assert parse_json('```json\n{"reply": "ok"}\n```') == {"reply": "ok"}
    assert parse_json('Mana: {"reply": "hi", "book_ids": [1]} tamom') == {"reply": "hi", "book_ids": [1]}


async def test_agent_includes_catalog_history_and_settings(session):
    llm = FakeLLM({"reply": "Bor, 79 000 so'm", "book_ids": ["4", "x"], "intent": "price"})
    agent = SalesAgent(llm)  # type: ignore[arg-type]
    c = await customers.get_or_create_telegram(session, 1, "Ali", None)
    await customers.log_message(session, c, "user", "Salom", "telegram")
    await customers.log_message(session, c, "ai", "Assalomu alaykum!", "telegram")
    await customers.log_message(session, c, "user", "Atom odatlar bormi", "telegram")
    r = await agent.reply(session, c, "Atom odatlar bormi", "telegram")
    system, prompt = llm.calls[0]
    assert "Kitob Do'koni" in system and "Telegram" in system
    assert "Atom odatlar" in prompt and "<history>" in prompt and "Assalomu alaykum!" in prompt
    assert prompt.count("Atom odatlar bormi") == 1  # current message not duplicated in history
    assert r.text == "Bor, 79 000 so'm" and r.book_ids == [4] and r.order is None


async def test_order_only_accepted_on_instagram(session):
    data = {
        "reply": "Rahmat!",
        "order": {"items": [{"book_id": 4, "quantity": 2}], "full_name": "Ali", "phone": "+998901234567",
                  "delivery_type": "pickup", "payment_method": "cash"},
    }
    tg = SalesAgent._to_reply(data, "telegram")
    ig = SalesAgent._to_reply(data, "instagram")
    assert tg.order is None
    assert ig.order is not None and ig.order.items == [(4, 2)] and ig.order.delivery_type == "pickup"
    no_phone = SalesAgent._to_reply({**data, "order": {**data["order"], "phone": ""}}, "instagram")
    assert no_phone.order is None


async def test_fallback_when_ai_down(session):
    agent = SalesAgent(FakeLLM(error=True))  # type: ignore[arg-type]
    c = await customers.get_or_create_telegram(session, 2, None, None)
    r = await agent.reply(session, c, "Привет, есть книги?", "telegram")
    assert r.needs_human and "Менеджер" in r.text
