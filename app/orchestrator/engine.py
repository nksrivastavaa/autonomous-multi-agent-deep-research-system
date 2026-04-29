from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator

from app.agents.planner import PlannerAgent
from app.agents.research import ResearchAgent
from app.agents.retriever import RetrieverAgent
from app.agents.synthesizer import SynthesisInput, SynthesizerAgent
from app.agents.tool import ToolAgent
from app.core.schemas import AgentStep, QueryResponse, Source
from app.embeddings.provider import EmbeddingProvider, get_embedding_provider
from app.evaluation.metrics import evaluate_answer
from app.llm.providers import get_llm_provider
from app.memory.redis_memory import ShortTermMemory
from app.memory.vector_memory import LongTermMemory
from app.tools.web_search import WebSearchTool
from app.vectorstore.faiss_store import FaissVectorStore

logger = logging.getLogger(__name__)


class ResearchOrchestrator:
    def __init__(self) -> None:
        self.llm = get_llm_provider()
        self.embeddings: EmbeddingProvider = get_embedding_provider()
        self.store = FaissVectorStore(self.embeddings.dimension)
        self.short_memory = ShortTermMemory()
        self.long_memory = LongTermMemory(self.embeddings, self.store)
        self.tool_agent = ToolAgent(WebSearchTool())
        self.planner = PlannerAgent(self.llm)
        self.researcher = ResearchAgent(self.tool_agent)
        self.retriever = RetrieverAgent(self.embeddings, self.store, self.long_memory)
        self.synthesizer = SynthesizerAgent(self.llm)
        self._connected = False

    async def startup(self) -> None:
        if not self._connected:
            await self.short_memory.connect()
            await self._seed_default_corpus()
            self._connected = True

    async def _seed_default_corpus(self) -> None:
        if self.store.index.ntotal > 0:
            return
        docs = [
            "Production RAG systems need strong chunking, embeddings, metadata filters, reranking, source citation, and evaluation.",
            "Multi-agent research workflows usually include planning, tool use, retrieval, synthesis, and verification stages.",
            "Async Python services should set timeouts, use asyncio.gather for independent work, and collect stage latency metrics.",
            "Memory should be split into short-term session history and long-term semantic storage to avoid prompt bloat.",
            "Observability for AI systems should log tool calls, model latency, retrieval quality, errors, and user-visible traces.",
        ]
        vectors = await self.embeddings.embed(docs)
        self.store.add(
            docs,
            vectors,
            [{"title": f"Seed architecture note {idx}", "source_type": "seed"} for idx in range(1, len(docs) + 1)],
        )

    async def run(self, query: str, user_id: str) -> QueryResponse:
        await self.startup()
        start = time.perf_counter()
        steps: list[AgentStep] = []
        stage_latency: dict[str, float] = {}
        await self.short_memory.append(user_id, "user", query)
        history = await self.short_memory.history(user_id)

        subtasks, plan_step = await self.planner.run_with_step(query)
        steps.append(plan_step)
        stage_latency["planning"] = plan_step.latency_ms

        research_task = self.researcher.run_with_step(subtasks)
        retrieval_task = self.retriever.run_with_step(query)
        (web_sources, research_step), (rag_sources, retrieval_step) = await asyncio.gather(research_task, retrieval_task)
        steps.extend([research_step, retrieval_step])
        stage_latency["web_research"] = research_step.latency_ms
        stage_latency["retrieval"] = retrieval_step.latency_ms

        payload = SynthesisInput(query=query, subtasks=subtasks, web_sources=web_sources, rag_sources=rag_sources, history=history)
        answer, synth_step = await self.synthesizer.run_with_step(payload)
        steps.append(synth_step)
        stage_latency["synthesis"] = synth_step.latency_ms

        sources = self._dedupe_sources(web_sources + rag_sources)
        total_latency = (time.perf_counter() - start) * 1000
        metrics = await evaluate_answer(self.embeddings, query, answer, sources, stage_latency, total_latency)

        await self.short_memory.append(user_id, "assistant", answer)
        await self.long_memory.remember_qa(query, answer, user_id)

        return QueryResponse(
            query=query,
            answer=answer,
            subtasks=subtasks,
            sources=sources,
            intermediate_steps=steps,
            metrics=metrics,
        )

    async def stream(self, query: str, user_id: str) -> AsyncIterator[str]:
        yield self._event("status", {"message": "Planning research tasks"})
        response = await self.run(query, user_id)
        for step in response.intermediate_steps:
            yield self._event("step", step.model_dump())
        yield self._event("final", response.model_dump())

    def _event(self, event: str, payload: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(payload, default=str)}\n\n"

    def _dedupe_sources(self, sources: list[Source]) -> list[Source]:
        seen: set[str] = set()
        deduped: list[Source] = []
        for source in sources:
            key = source.url or f"{source.title}:{source.snippet[:80]}"
            if key in seen:
                continue
            seen.add(key)
            deduped.append(source)
        return deduped


orchestrator = ResearchOrchestrator()
