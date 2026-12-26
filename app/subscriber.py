import asyncio
import json
import aio_pika
from sqlalchemy import select
from app.events import RABBITMQ_URL
from app.main import Subscription, Notification
from app.database import SessionLocal

async def save_notifications(book: dict):
    async with SessionLocal() as db:
        result = await db.execute(select(Subscription.user_id))
        for user_id in result.scalars().all():
            db.add(Notification(
                user_id=user_id,
                book_id=book["id"],
                message=f"New book: {book['title']} by {book['author']}",
            ))
        await db.commit()

async def main():
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            "book_events", aio_pika.ExchangeType.FANOUT, durable=True
        )
        queue = await channel.declare_queue("new_book_notifications", durable=True)
        await queue.bind(exchange)
        print("Waiting for new books...")

        async with queue.iterator() as messages:
            async for message in messages:
                async with message.process():
                    await save_notifications(json.loads(message.body))
                    print("Notifications saved")

asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)