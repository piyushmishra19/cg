import enum
import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


from app.db.session import Base, TimestampMixin, UUIDPrimaryKeyMixin


class RoleName(str, enum.Enum):
    PATIENT = "PATIENT"
    PROVIDER = "PROVIDER"
    LAB = "LAB"
    INSURER = "INSURER"
    ADMIN = "ADMIN"


class VisitStatus(str, enum.Enum):
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class OrderStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class TestStatus(str, enum.Enum):
    ORDERED = "ORDERED"
    CHECKED_IN = "CHECKED_IN"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    REPORT_AVAILABLE = "REPORT_AVAILABLE"
    PENDING = "PENDING"
    SCHEDULED = "SCHEDULED"
    CANCELLED = "CANCELLED"


class ReportStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    PROCESSING = "PROCESSING"
    REVIEWED = "REVIEWED"
    ARCHIVED = "ARCHIVED"


class AuthorizationStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    DOCUMENTATION_REQUIRED = "DOCUMENTATION_REQUIRED"
    APPROVED = "APPROVED"
    DENIED = "DENIED"
    CANCELLED = "CANCELLED"
    APPEAL_REQUIRED = "APPEAL_REQUIRED"


class NotificationType(str, enum.Enum):
    GENERAL = "GENERAL"
    REPORT_READY = "REPORT_READY"
    TEST_COMPLETED = "TEST_COMPLETED"
    AUTHORIZATION_UPDATE = "AUTHORIZATION_UPDATE"
    VISIT_REMINDER = "VISIT_REMINDER"
    ORDER_CREATED = "ORDER_CREATED"
    CHECK_IN = "CHECK_IN"


class Priority(str, enum.Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    URGENT = "URGENT"


class Role(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "roles"

    name: Mapped[RoleName] = mapped_column(
        Enum(RoleName, name="role_name", native_enum=False), unique=True, nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(String(255))

    users: Mapped[list["User"]] = relationship(back_populates="role")


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("roles.id"), nullable=False)

    role: Mapped["Role"] = relationship(back_populates="users")
    patient_profile: Mapped[Optional["Patient"]] = relationship(back_populates="user", uselist=False)
    provider_profile: Mapped[Optional["Provider"]] = relationship(back_populates="user", uselist=False)
    lab_profile: Mapped[Optional["LaboratoryStaff"]] = relationship(back_populates="user", uselist=False)
    insurer_profile: Mapped[Optional["InsurerStaff"]] = relationship(back_populates="user", uselist=False)
    notifications: Mapped[list["Notification"]] = relationship(back_populates="user")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")


class Patient(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "patients"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), unique=True)
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date)
    gender: Mapped[Optional[str]] = mapped_column(String(20))
    blood_group: Mapped[Optional[str]] = mapped_column(String(10))
    address: Mapped[Optional[str]] = mapped_column(Text)
    emergency_contact: Mapped[Optional[str]] = mapped_column(String(255))
    medical_history: Mapped[Optional[str]] = mapped_column(Text)
    allergies: Mapped[Optional[str]] = mapped_column(Text)
    coordination_stage: Mapped[str] = mapped_column(String(50), default="NEW_PATIENT")

    user: Mapped["User"] = relationship(back_populates="patient_profile")
    visits: Mapped[list["Visit"]] = relationship(back_populates="patient")
    diagnostic_orders: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="patient")
    reports: Mapped[list["Report"]] = relationship(back_populates="patient")
    authorizations: Mapped[list["Authorization"]] = relationship(back_populates="patient")
    insurance_policies: Mapped[list["InsurancePolicy"]] = relationship(back_populates="patient")


class Provider(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "providers"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), unique=True)
    specialty: Mapped[Optional[str]] = mapped_column(String(120))
    license_number: Mapped[Optional[str]] = mapped_column(String(80))
    hospital: Mapped[Optional[str]] = mapped_column(String(255))
    department: Mapped[Optional[str]] = mapped_column(String(120))

    user: Mapped["User"] = relationship(back_populates="provider_profile")
    visits: Mapped[list["Visit"]] = relationship(back_populates="provider")
    diagnostic_orders: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="provider")
    authorizations: Mapped[list["Authorization"]] = relationship(back_populates="provider")


class Laboratory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "laboratories"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    address: Mapped[Optional[str]] = mapped_column(Text)
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    staff: Mapped[list["LaboratoryStaff"]] = relationship(back_populates="laboratory")
    diagnostic_orders: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="laboratory")
    reports: Mapped[list["Report"]] = relationship(back_populates="laboratory")


class LaboratoryStaff(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "laboratory_staff"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), unique=True)
    laboratory_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("laboratories.id"))
    title: Mapped[Optional[str]] = mapped_column(String(120))

    user: Mapped["User"] = relationship(back_populates="lab_profile")
    laboratory: Mapped["Laboratory"] = relationship(back_populates="staff")


class Insurer(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "insurers"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    website: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    staff: Mapped[list["InsurerStaff"]] = relationship(back_populates="insurer")
    authorizations: Mapped[list["Authorization"]] = relationship(back_populates="insurer")
    insurance_policies: Mapped[list["InsurancePolicy"]] = relationship(back_populates="insurer")


class InsurerStaff(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "insurer_staff"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), unique=True)
    insurer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("insurers.id"))
    title: Mapped[Optional[str]] = mapped_column(String(120))

    user: Mapped["User"] = relationship(back_populates="insurer_profile")
    insurer: Mapped["Insurer"] = relationship(back_populates="staff")


class Visit(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "visits"

    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("patients.id"))
    provider_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("providers.id"))
    visit_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    visit_type: Mapped[str] = mapped_column(String(80), default="CONSULTATION")
    status: Mapped[VisitStatus] = mapped_column(
        Enum(VisitStatus, name="visit_status", native_enum=False), default=VisitStatus.SCHEDULED
    )
    chief_complaint: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    patient: Mapped["Patient"] = relationship(back_populates="visits")
    provider: Mapped["Provider"] = relationship(back_populates="visits")
    diagnostic_orders: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="visit")
    authorizations: Mapped[list["Authorization"]] = relationship(back_populates="visit")


class DiagnosticOrder(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "diagnostic_orders"

    order_number: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    visit_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("visits.id"))
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("patients.id"))
    provider_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("providers.id"))
    laboratory_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("laboratories.id"))
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status", native_enum=False), default=OrderStatus.PENDING
    )
    priority: Mapped[Priority] = mapped_column(
        Enum(Priority, name="priority", native_enum=False), default=Priority.NORMAL
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)
    qr_token: Mapped[str] = mapped_column(String(64), unique=True, index=True, default=lambda: uuid.uuid4().hex)
    qr_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    checked_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ordered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    visit: Mapped[Optional["Visit"]] = relationship(back_populates="diagnostic_orders")
    patient: Mapped["Patient"] = relationship(back_populates="diagnostic_orders")
    provider: Mapped["Provider"] = relationship(back_populates="diagnostic_orders")
    laboratory: Mapped["Laboratory"] = relationship(back_populates="diagnostic_orders")
    tests: Mapped[list["DiagnosticTest"]] = relationship(back_populates="order", cascade="all, delete-orphan")


class DiagnosticTest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "diagnostic_tests"

    diagnostic_order_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("diagnostic_orders.id"))
    test_name: Mapped[str] = mapped_column(String(255), nullable=False)
    test_code: Mapped[Optional[str]] = mapped_column(String(50))
    status: Mapped[TestStatus] = mapped_column(
        Enum(TestStatus, name="test_status", native_enum=False), default=TestStatus.ORDERED
    )
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    order: Mapped["DiagnosticOrder"] = relationship(back_populates="tests")
    report: Mapped[Optional["Report"]] = relationship(back_populates="diagnostic_test", uselist=False)


class Report(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reports"

    diagnostic_test_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("diagnostic_tests.id"), unique=True)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("patients.id"))
    laboratory_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("laboratories.id"))
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(500))
    content_type: Mapped[Optional[str]] = mapped_column(String(120))
    file_size_bytes: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, name="report_status", native_enum=False), default=ReportStatus.UPLOADED
    )
    summary: Mapped[Optional[str]] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    diagnostic_test: Mapped["DiagnosticTest"] = relationship(back_populates="report")
    patient: Mapped["Patient"] = relationship(back_populates="reports")
    laboratory: Mapped["Laboratory"] = relationship(back_populates="reports")


class Authorization(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "authorizations"

    authorization_number: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("patients.id"))
    provider_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("providers.id"))
    insurer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("insurers.id"))
    visit_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("visits.id"))
    procedure: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[AuthorizationStatus] = mapped_column(
        Enum(AuthorizationStatus, name="authorization_status", native_enum=False),
        default=AuthorizationStatus.DRAFT,
    )
    priority: Mapped[Priority] = mapped_column(
        Enum(Priority, name="auth_priority", native_enum=False), default=Priority.NORMAL
    )
    clinical_notes: Mapped[Optional[str]] = mapped_column(Text)
    estimated_cost: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    decision_notes: Mapped[Optional[str]] = mapped_column(Text)
    reviewed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"))

    patient: Mapped["Patient"] = relationship(back_populates="authorizations")
    provider: Mapped["Provider"] = relationship(back_populates="authorizations")
    insurer: Mapped["Insurer"] = relationship(back_populates="authorizations")
    visit: Mapped[Optional["Visit"]] = relationship(back_populates="authorizations")
    documents: Mapped[list["AuthorizationDocument"]] = relationship(back_populates="authorization", cascade="all, delete-orphan")
    evidence: Mapped[list["AuthorizationEvidence"]] = relationship(back_populates="authorization", cascade="all, delete-orphan")


class AuthorizationDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "authorization_documents"

    authorization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("authorizations.id"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    document_type: Mapped[str] = mapped_column(String(80), nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(500))
    is_required: Mapped[bool] = mapped_column(Boolean, default=False)
    is_provided: Mapped[bool] = mapped_column(Boolean, default=False)

    authorization: Mapped["Authorization"] = relationship(back_populates="documents")


class AuthorizationEvidence(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "authorization_evidence"

    authorization_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("authorizations.id"))
    evidence_type: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[Optional[str]] = mapped_column(String(255))
    metadata_json: Mapped[Optional[dict]] = mapped_column(JSON)
    diagnostic_order_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("diagnostic_orders.id")
    )
    diagnostic_test_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("diagnostic_tests.id")
    )
    report_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("reports.id"))

    authorization: Mapped["Authorization"] = relationship(back_populates="evidence")


class InsurancePolicy(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "insurance_policies"

    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("patients.id"))
    insurer_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("insurers.id"))
    policy_number: Mapped[str] = mapped_column(String(80), nullable=False)
    group_number: Mapped[Optional[str]] = mapped_column(String(80))
    effective_date: Mapped[Optional[date]] = mapped_column(Date)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)

    patient: Mapped["Patient"] = relationship(back_populates="insurance_policies")
    insurer: Mapped["Insurer"] = relationship(back_populates="insurance_policies")
    sections: Mapped[list["PolicySection"]] = relationship(back_populates="policy", cascade="all, delete-orphan")


class PolicySection(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "policy_sections"

    insurance_policy_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("insurance_policies.id"))
    section_code: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text)
    coverage_details: Mapped[Optional[str]] = mapped_column(Text)

    policy: Mapped["InsurancePolicy"] = relationship(back_populates="sections")


class Notification(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "notifications"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"))
    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, name="notification_type", native_enum=False), default=NotificationType.GENERAL
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    link: Mapped[Optional[str]] = mapped_column(String(500))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="notifications")


class AuditLog(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "audit_logs"

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(80))
    details: Mapped[Optional[str]] = mapped_column(Text)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[Optional["User"]] = relationship(back_populates="audit_logs")


class AIDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "ai_documents"
    __table_args__ = (UniqueConstraint("source_type", "source_id", name="uq_ai_documents_source"),)

    source_type: Mapped[str] = mapped_column(String(80), nullable=False)
    source_id: Mapped[Optional[str]] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSON)

    chunks: Mapped[list["AIChunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")


class AIChunk(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "ai_chunks"

    document_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("ai_documents.id"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[Optional[list]] = mapped_column(JSON)
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSON)

    document: Mapped["AIDocument"] = relationship(back_populates="chunks")
