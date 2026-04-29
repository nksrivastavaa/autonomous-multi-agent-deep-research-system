from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3)
    user_id: str = Field(..., min_length=1)


class Source(BaseModel):
    title: str
    url: str | None = None
    snippet: str
    score: float | None = None
    source_type: str = "web"


class AgentStep(BaseModel):
    agent: str
    action: str
    latency_ms: float
    output: str | list[str] | dict


class EvaluationMetrics(BaseModel):
    latency_ms: float
    stage_latency_ms: dict[str, float]
    answer_relevance: float
    context_precision: float
    hallucination_risk: str
    hallucination_flags: list[str]


class QueryResponse(BaseModel):
    query: str
    answer: str
    subtasks: list[str]
    sources: list[Source]
    intermediate_steps: list[AgentStep]
    metrics: EvaluationMetrics
