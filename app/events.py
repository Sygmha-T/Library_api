import json
import aio_pika

RABBITMQ_URL = "amqp://guest:guest@localhost/"

async def publish_new_book(book_id: int, title:str, author: str):
    connection = await aio_pika.connect(RABBITMQ_URL, timeout=5)
    async with connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            "book_events", aio_pika.ExchangeType.FANOUT, durable=True
        )
        body = json.dumps({"id": book_id, "title": title, "author": author})
        await exchange.publish(
            aio_pika.Message(body.encode(), delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
            routing_key="",
        )