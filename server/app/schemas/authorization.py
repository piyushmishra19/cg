from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AuthorizationDocumentCreate(BaseModel):
    name: str
    document_type: str
    file_path: Optional[str] = None
    is_required: bool = False
    is_provided: bool = False


class AuthorizationDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    authorization_id: UUID
    name: str
    document_type: str
    file_path: Optional[str] = None
    is_required: bool
    is_provided: bool


class AuthorizationEvidenceCreate(BaseModel):
    evidence_type: str
    description: str
    source: Optional[str] = None
    metadata_json: Optional[dict] = None
    diagnostic_order_id: Optional[UUID] = None
    diagnostic_test_id: Optional[UUID] = None
    report_id: Optional[UUID] = None


class AuthorizationEvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    authorization_id: UUID
    evidence_type: str
    description: str
    source: Optional[str] = None
    metadata_json: Optional[dict] = None
    diagnostic_order_id: Optional[UUID] = None
    diagnostic_test_id: Optional[UUID] = None
    report_id: Optional[UUID] = None


class AuthorizationCreate(BaseModel):
    patient_id: UUID
    insurer_id: Optional[UUID] = None
    visit_id: Optional[UUID] = None
    procedure: str
    priority: str = "NORMAL"
    clinical_notes: Optional[str] = None
    estimated_cost: Optional[float] = None
    documents: list[AuthorizationDocumentCreate] = Field(default_factory=list)
    evidence: list[AuthorizationEvidenceCreate] = Field(default_factory=list)


class AuthorizationUpdate(BaseModel):
    procedure: Optional[str] = None
    insurer_id: Optional[UUID] = None
    visit_id: Optional[UUID] = None
    priority: Optional[str] = None
    clinical_notes: Optional[str] = None
    estimated_cost: Optional[float] = None


class AuthorizationDecisionRequest(BaseModel):
    notes: Optional[str] = None


class AuthorizationDenyRequest(BaseModel):
    reason: str = Field(min_length=1)


class AuthorizationRequestInfo(BaseModel):
    message: str = Field(min_length=1)


class AuthorizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    authorization_number: str
    patient_id: UUID
    provider_id: UUID
    insurer_id: UUID
    visit_id: Optional[UUID] = None
    patient_name: Optional[str] = None
    provider_name: Optional[str] = None
    insurer_name: Optional[str] = None
    procedure: str
    status: str
    priority: str
    clinical_notes: Optional[str] = None
    estimated_cost: Optional[float] = None
    submitted_at: Optional[datetime] = None
    decided_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    reviewed_by_user_id: Optional[UUID] = None
    decision_notes: Optional[str] = None
    documents: list[AuthorizationDocumentRead] = Field(default_factory=list)
    evidence: list[AuthorizationEvidenceRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ProcedureCatalogItem(BaseModel):
    code: str
    name: str
    typical_cost: Optional[float] = None


class InsurerDirectoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    code: str
