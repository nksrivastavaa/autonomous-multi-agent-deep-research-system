from __future__ import annotations

from app.agents.base import BaseAgent
from app.core.schemas import Source
from app.tools.web_search import WebSearchTool


class ToolAgent(BaseAgent[str, list[Source]]):
    name = "ToolAgent"

    def __init__(self, web_search: WebSearchTool) -> None:
        super().__init__()
        self.web_search = web_search

    async def run(self, payload: str) -> list[Source]:
        return await self.web_search.search(payload)

    def _summarize(self, output: list[Source]) -> dict:
        return {"sources": [source.model_dump() for source in output[:3]]}
