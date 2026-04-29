from __future__ import annotations

from app.agents.base import BaseAgent
from app.core.schemas import Source
from app.embeddings.provider import EmbeddingProvider
from app.memory.vector_memory import LongTermMemory
from app.vectorstore.faiss_store import FaissVectorStore


class RetrieverAgent(BaseAgent[str, list[Source]]):
    name = "RetrieverAgent"

    def __init__(self, embeddings: EmbeddingProvider, store: FaissVectorStore, long_term_memory: LongTermMemory) -> None:
        super().__init__()
        self.embeddings = embeddings
        self.store = store
        self.long_term_memory = long_term_memory

    async def run(self, payload: str) -> list[Source]:
        vector = (await self.embeddings.embed([payload]))[0]
        docs = self.store.search(vector, top_k=5)
        memories = await self.long_term_memory.recall(payload, top_k=2)
        return docs + [memory for memory in memories if memory.snippet not in {doc.snippet for doc in docs}]

    def _summarize(self, output: list[Source]) -> dict:
        return {"retrieved_count": len(output), "titles": [source.title for source in output[:5]]}
