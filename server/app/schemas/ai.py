from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AIDocumentInput(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    text: Optional[str] = None
    source_id: Optional[str] = None


class SummarizePatientRequest(BaseModel):
    patient_id: Optional[UUID] = None
    question: Optional[str] = None


class DiagnosticAssistantRequest(BaseModel):
    question: str = Field(min_length=1)
    patient_id: Optional[UUID] = None
    diagnostic_order_id: Optional[UUID] = None
    documents: Optional[list[AIDocumentInput]] = None


class PriorAuthorizationAssistantRequest(BaseModel):
    authorization_id: UUID
    question: Optional[str] = None


class RetrieveRequest(BaseModel):
    query: str = Field(min_length=1)
    patient_id: Optional[UUID] = None
    top_k: int = Field(default=5, ge=1, le=20)
    documents: Optional[list[AIDocumentInput]] = None


class AISourceRead(BaseModel):
    title: str
    source_type: str
    source_id: Optional[str] = None
    excerpt: str
    score: float
    document_id: str
    chunk_id: str


class AIResponseRead(BaseModel):
    generated_response: str
    known_facts: list[str]
    retrieved_information: list[str]
    generated_summary: str
    sources: list[AISourceRead]
    confidence: str
    timestamp: datetime | str
    provider: str
    model: str
    embedding_provider: str
    embedding_model: str
    audit_id: str
    advisory_notice: str
    evidence_available: bool
    findings: Optional[list[str]] = None
    missing_information: Optional[list[str]] = None
    follow_up_questions: Optional[list[str]] = None
    evidence_found: Optional[list[str]] = None
    evidence_missing: Optional[list[str]] = None
    questions_for_provider: Optional[list[str]] = None
    decision: Optional[str] = None
