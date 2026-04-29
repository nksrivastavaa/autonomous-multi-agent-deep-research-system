from __future__ import annotations

from app.agents.base import BaseAgent
from app.core.schemas import Source
from app.llm.providers import LLMProvider


class SynthesisInput(dict):
    query: str
    subtasks: list[str]
    web_sources: list[Source]
    rag_sources: list[Source]
    history: list[dict[str, str]]


class SynthesizerAgent(BaseAgent[SynthesisInput, str]):
    name = "SynthesizerAgent"

    def __init__(self, llm: LLMProvider) -> None:
        super().__init__()
        self.llm = llm

    async def run(self, payload: SynthesisInput) -> str:
        sources = payload["web_sources"] + payload["rag_sources"]
        context = "\n\n".join(
            f"[{idx}] {source.title}\nURL: {source.url or 'local'}\n{source.snippet}"
            for idx, source in enumerate(sources[:10], start=1)
        )
        history = "\n".join(f"{item['role']}: {item['content']}" for item in payload["history"][-6:])
        prompt = f"""
Answer the query using the provided context. Cite sources inline as [1], [2] when relevant.
Be explicit about uncertainty and do not invent facts beyond the context.

Query:
{payload["query"]}

Research plan:
{chr(10).join("- " + task for task in payload["subtasks"])}

Conversation history:
{history}

Context:
{context}

Return:
1. A direct answer
2. Key evidence
3. Practical implications
4. Limitations or uncertainty
"""
        return await self.llm.generate("You synthesize grounded research answers.", prompt)
