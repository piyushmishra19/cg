"""Vector storage abstraction for CareGate RAG.

Persistent embeddings are stored as JSON on the existing PostgreSQL database
(and SQLite in tests) and ranked with cosine similarity. pgvector is not
enabled: pytest uses in-memory SQLite, and a Postgres-only vector type would
require a destabilizing migration. Retrieval APIs remain unchanged.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.ai.retrieval import ChunkStore, InMemoryChunkStore
from app.services.ai_index_store import SqlAlchemyChunkStore

VECTOR_BACKEND = "sqlalchemy_json_cosine"
PGVECTOR_ENABLED = False


def get_persistent_vector_store(db: Session) -> ChunkStore:
    return SqlAlchemyChunkStore(db)


def get_ephemeral_vector_store() -> ChunkStore:
    return InMemoryChunkStore()
