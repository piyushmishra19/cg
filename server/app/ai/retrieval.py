from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.ai.embeddings import EmbeddingProvider, get_embedding_provider
from app.ai.extraction import DocumentChunk, process_document


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


@dataclass
class StoredChunk:
    chunk_id: str
    document_id: str
    content: str
    embedding: list[float]
    title: str
    source_type: str
    source_id: str | None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    content: str
    score: float
    title: str
    source_type: str
    source_id: str | None
    metadata: dict[str, Any]


class ChunkStore(Protocol):
    def upsert_document(
        self,
        *,
        title: str,
        content: str,
        source_type: str,
        source_id: str | None,
        chunks: list[tuple[DocumentChunk, list[float]]],
        extra_metadata: dict[str, Any] | None = None,
    ) -> str:
        ...

    def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int = 5,
        source_types: list[str] | None = None,
        source_ids: list[str] | None = None,
        patient_id: str | None = None,
    ) -> list[RetrievedChunk]:
        ...


class InMemoryChunkStore:
    def __init__(self):
        self.documents: dict[str, dict[str, Any]] = {}
        self.chunks: list[StoredChunk] = []

    def upsert_document(
        self,
        *,
        title: str,
        content: str,
        source_type: str,
        source_id: str | None,
        chunks: list[tuple[DocumentChunk, list[float]]],
        extra_metadata: dict[str, Any] | None = None,
    ) -> str:
        if source_id:
            self.chunks = [
                chunk
                for chunk in self.chunks
                if not (chunk.source_type == source_type and chunk.source_id == source_id)
            ]
            for doc_id, doc in list(self.documents.items()):
                if doc["source_type"] == source_type and doc["source_id"] == source_id:
                    self.documents.pop(doc_id, None)
        document_id = str(uuid.uuid4())
        self.documents[document_id] = {
            "title": title,
            "content": content,
            "source_type": source_type,
            "source_id": source_id,
            "extra_metadata": extra_metadata or {},
        }
        for chunk, embedding in chunks:
            self.chunks.append(
                StoredChunk(
                    chunk_id=str(uuid.uuid4()),
                    document_id=document_id,
                    content=chunk.content,
                    embedding=embedding,
                    title=title,
                    source_type=source_type,
                    source_id=source_id,
                    metadata={**(extra_metadata or {}), **chunk.metadata},
                )
            )
        return document_id

    def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int = 5,
        source_types: list[str] | None = None,
        source_ids: list[str] | None = None,
        patient_id: str | None = None,
    ) -> list[RetrievedChunk]:
        scored: list[RetrievedChunk] = []
        for chunk in self.chunks:
            if source_types and chunk.source_type not in source_types:
                continue
            if source_ids and chunk.source_id not in source_ids:
                continue
            if patient_id and chunk.metadata.get("patient_id") not in {patient_id, None}:
                if chunk.metadata.get("patient_id") != patient_id:
                    continue
            score = cosine_similarity(query_embedding, chunk.embedding)
            scored.append(
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    score=score,
                    title=chunk.title,
                    source_type=chunk.source_type,
                    source_id=chunk.source_id,
                    metadata=chunk.metadata,
                )
            )
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[: max(top_k, 0)]


def ingest_text(
    store: ChunkStore,
    document: Any,
    *,
    title: str,
    source_type: str,
    source_id: str | None = None,
    extra_metadata: dict[str, Any] | None = None,
    embedder: EmbeddingProvider | None = None,
    chunk_size: int = 500,
    overlap: int = 80,
) -> tuple[str, str]:
    embedder = embedder or get_embedding_provider()
    text, chunks = process_document(
        document,
        title=title,
        source_type=source_type,
        source_id=source_id,
        extra_metadata=extra_metadata,
        chunk_size=chunk_size,
        overlap=overlap,
    )
    if not chunks:
        raise ValueError("Document contained no extractable text")
    embedded = [(chunk, embedder.embed(chunk.content)) for chunk in chunks]
    document_id = store.upsert_document(
        title=title,
        content=text,
        source_type=source_type,
        source_id=source_id,
        chunks=embedded,
        extra_metadata=extra_metadata,
    )
    return document_id, text


def retrieve(
    store: ChunkStore,
    query: str,
    *,
    top_k: int = 5,
    embedder: EmbeddingProvider | None = None,
    source_types: list[str] | None = None,
    source_ids: list[str] | None = None,
    patient_id: str | None = None,
) -> list[RetrievedChunk]:
    embedder = embedder or get_embedding_provider()
    return store.search(
        embedder.embed(query),
        top_k=top_k,
        source_types=source_types,
        source_ids=source_ids,
        patient_id=patient_id,
    )


def build_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return ""
    parts = []
    for index, chunk in enumerate(chunks, start=1):
        parts.append(
            f"[{index}] {chunk.title} ({chunk.source_type}"
            f"{':' + chunk.source_id if chunk.source_id else ''})\n{chunk.content}"
        )
    return "\n\n".join(parts)
