import pytest

from app.orchestrator.engine import ResearchOrchestrator


@pytest.mark.asyncio
async def test_orchestrator_runs_end_to_end() -> None:
    orchestrator = ResearchOrchestrator()
    response = await orchestrator.run("How should I build production RAG?", "test-user")
    assert response.answer
    assert response.subtasks
    assert response.sources
    assert response.metrics.latency_ms > 0
