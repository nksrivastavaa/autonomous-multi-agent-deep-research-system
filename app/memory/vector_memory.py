from __future__ import annotations

from app.core.schemas import Source
from app.embeddings.provider import EmbeddingProvider
from app.vectorstore.faiss_store import FaissVectorStore


class LongTermMemory:
    def __init__(self, embeddings: EmbeddingProvider, store: FaissVectorStore) -> None:
        self.embeddings = embeddings
        self.store = store

    async def remember_qa(self, query: str, answer: str, user_id: str) -> None:
        text = f"User question: {query}\nAnswer: {answer}"
        vector = (await self.embeddings.embed([text]))[0]
        self.store.add([text], [vector], [{"title": f"Past Q&A for {user_id}", "source_type": "memory"}])

    async def recall(self, query: str, top_k: int = 3) -> list[Source]:
        vector = (await self.embeddings.embed([query]))[0]
        return self.store.search(vector, top_k=top_k)
