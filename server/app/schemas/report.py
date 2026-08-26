from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ReportBase(BaseModel):
    diagnostic_test_id: UUID
    patient_id: UUID
    laboratory_id: UUID
    file_name: str
    file_path: Optional[str] = None
    content_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    summary: Optional[str] = None


class ReportCreate(ReportBase):
    status: str = "UPLOADED"


class ReportUpdate(BaseModel):
    status: Optional[str] = None
    summary: Optional[str] = None
    file_path: Optional[str] = None
    reviewed_at: Optional[datetime] = None


class ReportRead(ReportBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    uploaded_at: datetime
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
