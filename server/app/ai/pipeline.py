from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.ai.embeddings import EmbeddingProvider, get_embedding_provider
from app.ai.providers import LLMProvider, get_llm_provider
from app.ai.retrieval import ChunkStore, RetrievedChunk, build_context, ingest_text, retrieve
from app.ai.safety import ADVISORY_NOTICE, confidence_from_scores, sanitize_generated_text


@dataclass
class SourceRef:
    title: str
    source_type: str
    source_id: str | None
    excerpt: str
    score: float
    document_id: str
    chunk_id: str


@dataclass
class ExplainableAIResult:
    generated_response: str
    known_facts: list[str]
    retrieved_information: list[str]
    generated_summary: str
    sources: list[SourceRef]
    confidence: str
    timestamp: str
    provider: str
    model: str
    embedding_provider: str
    embedding_model: str
    audit_id: str
    advisory_notice: str
    evidence_available: bool
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        return payload


def sources_from_chunks(chunks: list[RetrievedChunk]) -> list[SourceRef]:
    return [
        SourceRef(
            title=chunk.title,
            source_type=chunk.source_type,
            source_id=chunk.source_id,
            excerpt=chunk.content[:280],
            score=round(chunk.score, 4),
            document_id=chunk.document_id,
            chunk_id=chunk.chunk_id,
        )
        for chunk in chunks
    ]


def wrap_result(
    *,
    generated_response: str,
    known_facts: list[str],
    chunks: list[RetrievedChunk],
    llm: LLMProvider,
    embedder: EmbeddingProvider,
    extra: dict[str, Any] | None = None,
    audit_id: str | None = None,
) -> ExplainableAIResult:
    sources = sources_from_chunks(chunks)
    evidence_available = bool(chunks)
    summary = sanitize_generated_text(generated_response)
    return ExplainableAIResult(
        generated_response=summary,
        known_facts=known_facts,
        retrieved_information=[chunk.content for chunk in chunks],
        generated_summary=summary,
        sources=sources,
        confidence=confidence_from_scores([chunk.score for chunk in chunks], evidence_available),
        timestamp=datetime.now(timezone.utc).isoformat(),
        provider=llm.name,
        model=llm.model,
        embedding_provider=embedder.name,
        embedding_model=embedder.model,
        audit_id=audit_id or str(uuid4()),
        advisory_notice=ADVISORY_NOTICE,
        evidence_available=evidence_available,
        extra=extra or {},
    )


def run_rag(
    store: ChunkStore,
    prompt: str,
    *,
    question: str,
    known_facts: list[str],
    top_k: int = 6,
    patient_id: str | None = None,
    llm: LLMProvider | None = None,
    embedder: EmbeddingProvider | None = None,
    extra: dict[str, Any] | None = None,
    audit_id: str | None = None,
) -> ExplainableAIResult:
    llm = llm or get_llm_provider()
    embedder = embedder or get_embedding_provider()
    chunks = retrieve(store, question, top_k=top_k, embedder=embedder, patient_id=patient_id)
    context = build_context(chunks)
    generated = llm.generate(prompt.format(question=question, facts="\n".join(f"- {item}" for item in known_facts) or "- none", context=context or "None"))
    return wrap_result(
        generated_response=generated,
        known_facts=known_facts,
        chunks=chunks,
        llm=llm,
        embedder=embedder,
        extra=extra,
        audit_id=audit_id,
    )


# Re-export ingest for callers that only import pipeline
index_document = ingest_text
