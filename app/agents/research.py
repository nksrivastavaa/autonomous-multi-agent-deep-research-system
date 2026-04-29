from __future__ import annotations

import asyncio

from app.agents.base import BaseAgent
from app.agents.tool import ToolAgent
from app.core.schemas import Source


class ResearchAgent(BaseAgent[list[str], list[Source]]):
    name = "ResearchAgent"

    def __init__(self, tool_agent: ToolAgent) -> None:
        super().__init__()
        self.tool_agent = tool_agent

    async def run(self, payload: list[str]) -> list[Source]:
        batches = await asyncio.gather(*(self.tool_agent.run(task) for task in payload))
        seen: set[str] = set()
        sources: list[Source] = []
        for batch in batches:
            for source in batch:
                key = source.url or source.title
                if key not in seen:
                    seen.add(key)
                    sources.append(source)
        return sources

    def _summarize(self, output: list[Source]) -> dict:
        return {"source_count": len(output), "titles": [source.title for source in output[:5]]}
