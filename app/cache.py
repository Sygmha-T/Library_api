import json
import os
from typing import Any
from dotenv import load_dotenv
from redis.asyncio import Redis
from redis.exceptions import RedisError

load_dotenv()

class Cache:
    def __init__(self, client: Redis):
        self.client = client

    async def get(self, key: str) -> Any:
        try:
            value = await self.client.get(key)
            return json.loads(value) if value else None
        except RedisError:
            return None

    async def set(self, key: str, value: Any, ttl: int = 60) -> None:
        try:
            await self.client.set(key, json.dumps(value), ex=ttl)
        except RedisError:
            pass

    async def delete(self, *keys: str) -> None:
        try:
            await self.client.delete(*keys)
        except RedisError:
            pass

redis_client = Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    socket_timeout=1,
    socket_connect_timeout=1,
)

def get_cache() -> Cache:
    return Cache(redis_client)