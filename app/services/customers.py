"""Customers and their chat history."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ChatMessage, Customer, utcnow


async def get_or_create_telegram(
    session: AsyncSession, telegram_id: int, full_name: str | None, username: str | None
) -> Customer:
    customer = (
        await session.execute(select(Customer).where(Customer.telegram_id == telegram_id))
    ).scalar_one_or_none()
    if customer is None:
        customer = Customer(platform="telegram", telegram_id=telegram_id, full_name=full_name, username=username)
        session.add(customer)
        await session.commit()
    elif username and customer.username != username:
        customer.username = username
        await session.commit()
    return customer


async def get_or_create_instagram(session: AsyncSession, instagram_id: str) -> Customer:
    customer = (
        await session.execute(select(Customer).where(Customer.instagram_id == instagram_id))
    ).scalar_one_or_none()
    if customer is None:
        customer = Customer(platform="instagram", instagram_id=instagram_id)
        session.add(customer)
        await session.commit()
    return customer


async def log_message(session: AsyncSession, customer: Customer, role: str, text: str, channel: str) -> None:
    session.add(ChatMessage(customer_id=customer.id, role=role, text=text, channel=channel))
    customer.last_message_at = utcnow()
    await session.commit()


async def history(session: AsyncSession, customer_id: int, limit: int = 12) -> list[ChatMessage]:
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.customer_id == customer_id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    rows.reverse()
    return rows


def format_history(messages: list[ChatMessage]) -> str:
    labels = {"user": "Mijoz", "ai": "Siz", "operator": "Do'kon xodimi"}
    return "\n".join(f"{labels.get(m.role, m.role)}: {m.text}" for m in messages)
