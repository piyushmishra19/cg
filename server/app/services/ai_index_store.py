from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session, joinedload

from app.ai.extraction import DocumentChunk
from app.ai.retrieval import RetrievedChunk, cosine_similarity
from app.models import AIChunk, AIDocument


class SqlAlchemyChunkStore:
    def __init__(self, db: Session):
        self.db = db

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
        existing = None
        if source_id:
            existing = (
                self.db.query(AIDocument)
                .filter(AIDocument.source_type == source_type, AIDocument.source_id == source_id)
                .first()
            )
        if existing:
            self.db.query(AIChunk).filter(AIChunk.document_id == existing.id).delete()
            existing.title = title
            existing.content = content
            existing.extra_metadata = extra_metadata or {}
            document = existing
        else:
            document = AIDocument(
                source_type=source_type,
                source_id=source_id,
                title=title,
                content=content,
                extra_metadata=extra_metadata or {},
            )
            self.db.add(document)
            self.db.flush()

        for chunk, embedding in chunks:
            self.db.add(
                AIChunk(
                    document_id=document.id,
                    chunk_index=chunk.index,
                    content=chunk.content,
                    embedding=embedding,
                    extra_metadata={**(extra_metadata or {}), **chunk.metadata},
                )
            )
        self.db.commit()
        self.db.refresh(document)
        return str(document.id)

    def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int = 5,
        source_types: list[str] | None = None,
        source_ids: list[str] | None = None,
        patient_id: str | None = None,
    ) -> list[RetrievedChunk]:
        query = self.db.query(AIChunk).options(joinedload(AIChunk.document))
        chunks = query.all()
        scored: list[RetrievedChunk] = []
        for chunk in chunks:
            document = chunk.document
            metadata = chunk.extra_metadata or {}
            if source_types and document.source_type not in source_types:
                continue
            if source_ids and document.source_id not in source_ids:
                continue
            if patient_id and metadata.get("patient_id") not in (None, patient_id):
                continue
            embedding = chunk.embedding or []
            score = cosine_similarity(query_embedding, embedding)
            scored.append(
                RetrievedChunk(
                    chunk_id=str(chunk.id),
                    document_id=str(document.id),
                    content=chunk.content,
                    score=score,
                    title=document.title,
                    source_type=document.source_type,
                    source_id=document.source_id,
                    metadata=metadata,
                )
            )
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[: max(top_k, 0)]
