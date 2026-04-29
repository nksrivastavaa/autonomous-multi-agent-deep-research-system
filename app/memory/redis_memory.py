from __future__ import annotations

import json
import logging
from collections import defaultdict

from redis.asyncio import Redis

from app.core.config import settings

logger = logging.getLogger(__name__)


class ShortTermMemory:
    def __init__(self) -> None:
        self.redis: Redis | None = None
        self.fallback: defaultdict[str, list[dict[str, str]]] = defaultdict(list)

    async def connect(self) -> None:
        try:
            self.redis = Redis.from_url(settings.redis_url, decode_responses=True)
            await self.redis.ping()
        except Exception as exc:
            logger.warning("Redis unavailable, using in-process memory: %s", exc)
            self.redis = None

    async def append(self, user_id: str, role: str, content: str) -> None:
        record = {"role": role, "content": content}
        if self.redis is None:
            self.fallback[user_id].append(record)
            return
        key = f"memory:short:{user_id}"
        await self.redis.rpush(key, json.dumps(record))
        await self.redis.expire(key, settings.memory_ttl_seconds)

    async def history(self, user_id: str, limit: int = 10) -> list[dict[str, str]]:
        if self.redis is None:
            return self.fallback[user_id][-limit:]
        key = f"memory:short:{user_id}"
        rows = await self.redis.lrange(key, max(0, -limit), -1)
        return [json.loads(row) for row in rows]
