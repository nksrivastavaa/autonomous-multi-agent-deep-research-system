from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings
from app.core.schemas import Source


@dataclass
class StoredDocument:
    id: str
    text: str
    metadata: dict[str, str]


class FaissVectorStore:
    """Small FAISS-backed vector store with a JSON document store."""

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.index_path = Path(settings.faiss_index_path)
        self.docstore_path = Path(settings.faiss_docstore_path)
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.docstore_path.parent.mkdir(parents=True, exist_ok=True)
        self.index = faiss.IndexFlatIP(dimension)
        self.documents: list[StoredDocument] = []
        self._load()

    def _load(self) -> None:
        if self.index_path.exists():
            self.index = faiss.read_index(str(self.index_path))
        if self.docstore_path.exists():
            raw_docs = json.loads(self.docstore_path.read_text(encoding="utf-8"))
            self.documents = [StoredDocument(**doc) for doc in raw_docs]

    def _persist(self) -> None:
        faiss.write_index(self.index, str(self.index_path))
        tmp_path = self.docstore_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps([asdict(doc) for doc in self.documents], indent=2), encoding="utf-8")
        os.replace(tmp_path, self.docstore_path)

    def add(self, texts: list[str], embeddings: list[list[float]], metadatas: list[dict[str, str]] | None = None) -> list[str]:
        if not texts:
            return []
        metadatas = metadatas or [{} for _ in texts]
        vectors = np.array(embeddings, dtype=np.float32)
        faiss.normalize_L2(vectors)
        ids: list[str] = []
        for text, metadata in zip(texts, metadatas, strict=True):
            doc_id = str(uuid.uuid4())
            ids.append(doc_id)
            self.documents.append(StoredDocument(id=doc_id, text=text, metadata=metadata))
        self.index.add(vectors)
        self._persist()
        return ids

    def search(self, embedding: list[float], top_k: int = 5) -> list[Source]:
        if self.index.ntotal == 0:
            return []
        vector = np.array([embedding], dtype=np.float32)
        faiss.normalize_L2(vector)
        scores, indices = self.index.search(vector, min(top_k, self.index.ntotal))
        results: list[Source] = []
        for score, idx in zip(scores[0], indices[0], strict=False):
            if idx < 0 or idx >= len(self.documents):
                continue
            doc = self.documents[int(idx)]
            results.append(
                Source(
                    title=doc.metadata.get("title", "Local document"),
                    url=doc.metadata.get("url"),
                    snippet=doc.text[:700],
                    score=float(score),
                    source_type=doc.metadata.get("source_type", "rag"),
                )
            )
        return results
