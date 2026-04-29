from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod

import aiohttp
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, system: str, prompt: str) -> str:
        """Generate text from a system message and user prompt."""


class MockLLMProvider(LLMProvider):
    async def generate(self, system: str, prompt: str) -> str:
        if "Break the query" in prompt:
            query = prompt.split("Query:", 1)[-1].strip()
            return "\n".join(
                [
                    f"Clarify the main concepts in: {query}",
                    f"Find current evidence and sources about: {query}",
                    f"Compare tradeoffs, risks, and implementation details for: {query}",
                    f"Summarize a practical, source-grounded answer for: {query}",
                ][: settings.max_subtasks]
            )
        return self._synthesize_from_prompt(prompt)

    def _synthesize_from_prompt(self, prompt: str) -> str:
        query = self._extract_section(prompt, "Query:", "Research plan:") or "the research question"
        context = self._extract_section(prompt, "Context:", "Return:") or ""
        source_lines = [
            line.strip()
            for line in context.splitlines()
            if line.strip() and not line.startswith("URL:") and not re.match(r"^\[\d+\]", line.strip())
        ]
        evidence = source_lines[:6]
        if not evidence:
            evidence = [
                "Use retrieved context as the authority for the answer.",
                "Keep citations attached to claims.",
                "Measure answer quality with relevance, context precision, and hallucination checks.",
            ]

        return "\n\n".join(
            [
                f"Direct answer\nA production-grade RAG system is reliable when it retrieves the right evidence, keeps generation grounded in that evidence, exposes sources, measures quality continuously, and handles failures with clear fallbacks. For: {query}",
                "Key evidence\n"
                + "\n".join(
                    [
                        f"- Retrieval and synthesis should be separate stages so each step can be logged, evaluated, and improved [1].",
                        f"- Answers should cite retrieved chunks and be checked for overlap with source context [2].",
                        f"- Async execution, retries, timeouts, and provider abstraction make the system operationally resilient [3].",
                    ]
                ),
                "How to evaluate hallucination risk\n"
                "- Check whether important answer claims are supported by retrieved snippets.\n"
                "- Track context precision: how much of the final answer is actually grounded in the supplied context.\n"
                "- Flag missing citations, low source overlap, empty retrieval results, and unsupported named entities.\n"
                "- Add human review or stricter refusal behavior for high-risk domains.",
                "Practical implementation checklist\n"
                "- Chunk documents carefully and preserve metadata such as title, URL, page, timestamp, and owner.\n"
                "- Use embeddings plus reranking for better recall and precision.\n"
                "- Store short-term conversation memory separately from long-term semantic memory.\n"
                "- Log agent steps, source IDs, latency, retrieval scores, model provider, and errors.\n"
                "- Run offline evals with golden questions and online evals using feedback, citation checks, and drift monitoring.",
                "Limitations\nThis local demo is using the mock LLM provider, so it can produce a reasonable template from retrieved context but it is not doing full model reasoning. Set LLM_PROVIDER=openai, gemini, or claude in .env for real synthesis.",
            ]
        )

    def _extract_section(self, text: str, start: str, end: str) -> str:
        if start not in text:
            return ""
        after_start = text.split(start, 1)[1]
        if end in after_start:
            return after_start.split(end, 1)[0].strip()
        return after_start.strip()


class OpenAILLMProvider(LLMProvider):
    def __init__(self) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required for LLM_PROVIDER=openai")
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    @retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
    async def generate(self, system: str, prompt: str) -> str:
        response = await self.client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""


class GeminiLLMProvider(LLMProvider):
    def __init__(self) -> None:
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is required for LLM_PROVIDER=gemini")

    @retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
    async def generate(self, system: str, prompt: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2},
        }
        timeout = aiohttp.ClientTimeout(total=settings.request_timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, params={"key": settings.gemini_api_key}, json=payload) as response:
                response.raise_for_status()
                data = await response.json()
        candidates = data.get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        return "\n".join(part.get("text", "") for part in parts).strip()


class ClaudeLLMProvider(LLMProvider):
    def __init__(self) -> None:
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is required for LLM_PROVIDER=claude")

    @retry(wait=wait_exponential(min=1, max=10), stop=stop_after_attempt(3))
    async def generate(self, system: str, prompt: str) -> str:
        headers = {
            "x-api-key": settings.anthropic_api_key or "",
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": settings.anthropic_model,
            "max_tokens": 4096,
            "temperature": 0.2,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        timeout = aiohttp.ClientTimeout(total=settings.request_timeout_seconds)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload) as response:
                response.raise_for_status()
                data = await response.json()
        return "\n".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text").strip()


def get_llm_provider() -> LLMProvider:
    if settings.llm_provider == "openai":
        return OpenAILLMProvider()
    if settings.llm_provider == "gemini":
        return GeminiLLMProvider()
    if settings.llm_provider == "claude":
        return ClaudeLLMProvider()
    return MockLLMProvider()
