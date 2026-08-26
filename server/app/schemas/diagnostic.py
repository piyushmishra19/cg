from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DiagnosticTestCreate(BaseModel):
    test_name: str
    test_code: Optional[str] = None
    status: str = "ORDERED"
    scheduled_at: Optional[datetime] = None


class DiagnosticTestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    diagnostic_order_id: UUID
    test_name: str
    test_code: Optional[str] = None
    status: str
    scheduled_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    report_id: Optional[UUID] = None

    @classmethod
    def from_orm_test(cls, test) -> "DiagnosticTestRead":
        report_id = test.report.id if getattr(test, "report", None) else None
        return cls(
            id=test.id,
            diagnostic_order_id=test.diagnostic_order_id,
            test_name=test.test_name,
            test_code=test.test_code,
            status=test.status.value if hasattr(test.status, "value") else str(test.status),
            scheduled_at=test.scheduled_at,
            completed_at=test.completed_at,
            report_id=report_id,
        )


class DiagnosticTestStatusUpdate(BaseModel):
    status: str


class DiagnosticOrderCreate(BaseModel):
    visit_id: Optional[UUID] = None
    patient_id: UUID
    provider_id: Optional[UUID] = None
    laboratory_id: Optional[UUID] = None
    priority: str = "NORMAL"
    notes: Optional[str] = None
    tests: list[DiagnosticTestCreate] = Field(default_factory=list)


class DiagnosticOrderUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    notes: Optional[str] = None


class DiagnosticOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_number: str
    qr_token: str
    qr_expires_at: Optional[datetime] = None
    qr_expired: bool = False
    checked_in_at: Optional[datetime] = None
    visit_id: Optional[UUID] = None
    patient_id: UUID
    provider_id: UUID
    laboratory_id: UUID
    patient_name: Optional[str] = None
    provider_name: Optional[str] = None
    laboratory_name: Optional[str] = None
    status: str
    priority: str
    notes: Optional[str] = None
    ordered_at: datetime
    tests: list[DiagnosticTestRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class DiagnosticCatalogItem(BaseModel):
    test_code: str
    test_name: str
    department: str


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: Optional[UUID] = None
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    details: Optional[str] = None
    created_at: datetime
