from __future__ import annotations

import time
from collections import OrderedDict

import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.schemas import Source


class TTLCache:
    def __init__(self, ttl_seconds: int, max_size: int = 256) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self.items: OrderedDict[str, tuple[float, list[Source]]] = OrderedDict()

    def get(self, key: str) -> list[Source] | None:
        record = self.items.get(key)
        if not record:
            return None
        created, value = record
        if time.time() - created > self.ttl_seconds:
            self.items.pop(key, None)
            return None
        self.items.move_to_end(key)
        return value

    def set(self, key: str, value: list[Source]) -> None:
        self.items[key] = (time.time(), value)
        self.items.move_to_end(key)
        while len(self.items) > self.max_size:
            self.items.popitem(last=False)


class WebSearchTool:
    def __init__(self) -> None:
        self.cache = TTLCache(settings.cache_ttl_seconds)

    async def search(self, query: str, top_k: int = 5) -> list[Source]:
        cached = self.cache.get(query)
        if cached is not None:
            return cached
        if settings.web_search_provider == "serpapi" and settings.serpapi_api_key:
            results = await self._serpapi_search(query, top_k)
        else:
            results = self._mock_search(query, top_k)
        self.cache.set(query, results)
        return results

    @retry(wait=wait_exponential(min=1, max=8), stop=stop_after_attempt(3))
    async def _serpapi_search(self, query: str, top_k: int) -> list[Source]:
        params = {
            "engine": "google",
            "q": query,
            "api_key": settings.serpapi_api_key,
            "num": top_k,
        }
        timeout = aiohttp.ClientTimeout(total=settings.web_search_timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get("https://serpapi.com/search.json", params=params) as response:
                response.raise_for_status()
                payload = await response.json()
        organic = payload.get("organic_results", [])[:top_k]
        return [
            Source(
                title=item.get("title", "Search result"),
                url=item.get("link"),
                snippet=item.get("snippet", ""),
                score=None,
                source_type="web",
            )
            for item in organic
        ]

    def _mock_search(self, query: str, top_k: int) -> list[Source]:
        templates = [
            ("Architecture patterns", "Use planning, retrieval, tool execution, synthesis, and evaluation as isolated stages."),
            ("RAG reliability", "Ground answers with cited chunks, rerank context, and measure faithfulness against retrieved evidence."),
            ("Async agent execution", "Run independent subtasks concurrently and propagate structured traces for observability."),
            ("Memory design", "Separate short-term conversational state from long-term semantic recall."),
            ("Production operations", "Add retries, timeouts, logging, health checks, and provider abstraction."),
        ]
        return [
            Source(
                title=f"{title}: {query}",
                url=f"https://example.com/research/{idx}",
                snippet=snippet,
                score=None,
                source_type="web",
            )
            for idx, (title, snippet) in enumerate(templates[:top_k], start=1)
        ]
