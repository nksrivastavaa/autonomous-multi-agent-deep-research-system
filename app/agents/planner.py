from __future__ import annotations

from app.agents.base import BaseAgent
from app.core.config import settings
from app.llm.providers import LLMProvider


class PlannerAgent(BaseAgent[str, list[str]]):
    name = "PlannerAgent"

    def __init__(self, llm: LLMProvider) -> None:
        super().__init__()
        self.llm = llm

    async def run(self, payload: str) -> list[str]:
        prompt = (
            "Break the query into concrete research sub-tasks. "
            "Return one concise sub-task per line, no numbering.\n\n"
            f"Query: {payload}"
        )
        raw = await self.llm.generate("You are a precise research planner.", prompt)
        subtasks = [line.strip(" -0123456789.") for line in raw.splitlines() if line.strip()]
        return subtasks[: settings.max_subtasks] or [payload]

    def _summarize(self, output: list[str]) -> list[str]:
        return output
