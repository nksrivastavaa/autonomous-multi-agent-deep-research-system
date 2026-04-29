from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from app.core.schemas import AgentStep

InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")


class BaseAgent(ABC, Generic[InputT, OutputT]):
    name: str

    def __init__(self) -> None:
        self.logger = logging.getLogger(self.name)

    async def run_with_step(self, payload: InputT) -> tuple[OutputT, AgentStep]:
        start = time.perf_counter()
        output = await self.run(payload)
        latency_ms = (time.perf_counter() - start) * 1000
        self.logger.info("agent_step_complete", extra={"agent": self.name, "latency_ms": latency_ms})
        return output, AgentStep(agent=self.name, action="run", latency_ms=latency_ms, output=self._summarize(output))

    @abstractmethod
    async def run(self, payload: InputT) -> OutputT:
        """Run the agent."""

    def _summarize(self, output: OutputT) -> str | list[str] | dict:
        return str(output)[:1000]
