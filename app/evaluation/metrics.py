from __future__ import annotations

import re

import numpy as np

from app.core.schemas import EvaluationMetrics, Source
from app.embeddings.provider import EmbeddingProvider


async def cosine_similarity(embeddings: EmbeddingProvider, left: str, right: str) -> float:
    left_vec, right_vec = await embeddings.embed([left, right])
    a = np.array(left_vec, dtype=np.float32)
    b = np.array(right_vec, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


async def evaluate_answer(
    embeddings: EmbeddingProvider,
    query: str,
    answer: str,
    sources: list[Source],
    stage_latency_ms: dict[str, float],
    total_latency_ms: float,
) -> EvaluationMetrics:
    context = "\n".join(source.snippet for source in sources)
    relevance = await cosine_similarity(embeddings, query, answer)
    answer_terms = {term for term in re.findall(r"[a-zA-Z]{5,}", answer.lower())}
    context_terms = {term for term in re.findall(r"[a-zA-Z]{5,}", context.lower())}
    overlap = len(answer_terms & context_terms) / max(1, len(answer_terms))
    flags: list[str] = []
    if not sources:
        flags.append("no_sources")
    if overlap < 0.2:
        flags.append("low_context_overlap")
    if answer.count("[") == 0 and sources:
        flags.append("missing_citations")
    risk = "low"
    if len(flags) >= 2:
        risk = "high"
    elif flags:
        risk = "medium"
    return EvaluationMetrics(
        latency_ms=total_latency_ms,
        stage_latency_ms=stage_latency_ms,
        answer_relevance=max(0.0, min(1.0, relevance)),
        context_precision=max(0.0, min(1.0, overlap)),
        hallucination_risk=risk,
        hallucination_flags=flags,
    )
