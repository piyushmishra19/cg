import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.core.access import WorkflowError, role_of
from app.core.config import get_settings
from app.core.permissions import RoleName
from app.models import (
    DiagnosticOrder,
    DiagnosticTest,
    Laboratory,
    Notification,
    NotificationType,
    OrderStatus,
    Patient,
    Priority,
    Provider,
    Report,
    ReportStatus,
    TestStatus,
    User,
)
from app.schemas.diagnostic import (
    DiagnosticCatalogItem,
    DiagnosticOrderCreate,
    DiagnosticOrderRead,
    DiagnosticOrderUpdate,
    DiagnosticTestRead,
)
from app.schemas.report import ReportRead

TEST_TRANSITIONS: dict[TestStatus, set[TestStatus]] = {
    TestStatus.ORDERED: {TestStatus.CHECKED_IN, TestStatus.CANCELLED},
    TestStatus.PENDING: {TestStatus.CHECKED_IN, TestStatus.CANCELLED},
    TestStatus.SCHEDULED: {TestStatus.CHECKED_IN, TestStatus.CANCELLED},
    TestStatus.CHECKED_IN: {TestStatus.IN_PROGRESS, TestStatus.CANCELLED},
    TestStatus.IN_PROGRESS: {TestStatus.COMPLETED, TestStatus.CANCELLED},
    TestStatus.COMPLETED: {TestStatus.REPORT_AVAILABLE},
    TestStatus.REPORT_AVAILABLE: set(),
    TestStatus.CANCELLED: set(),
}

ORDERED_LIKE = {TestStatus.ORDERED, TestStatus.PENDING, TestStatus.SCHEDULED}

ALLOWED_REPORT_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

_MIME_SIGNATURES = {
    "application/pdf": (b"%PDF",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG",),
    "image/webp": (b"RIFF",),
}


def _content_matches_mime(mime: str, data: bytes) -> bool:
    signatures = _MIME_SIGNATURES.get(mime)
    if not signatures:
        return False
    if mime == "image/webp":
        return data.startswith(b"RIFF") and b"WEBP" in data[:16]
    return any(data.startswith(sig) for sig in signatures)

DIAGNOSTIC_CATALOG = [
    DiagnosticCatalogItem(test_code="CBC", test_name="Complete Blood Count", department="Hematology"),
    DiagnosticCatalogItem(test_code="LIPID", test_name="Lipid Panel", department="Chemistry"),
    DiagnosticCatalogItem(test_code="HBA1C", test_name="HbA1c", department="Chemistry"),
    DiagnosticCatalogItem(test_code="THYROID", test_name="Thyroid Panel (TSH, T3, T4)", department="Chemistry"),
    DiagnosticCatalogItem(test_code="URINALYSIS", test_name="Urinalysis", department="Chemistry"),
    DiagnosticCatalogItem(test_code="XRAY", test_name="Chest X-Ray", department="Radiology"),
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class DiagnosticOrderService:
    def __init__(self, db: Session):
        self.db = db

    def catalog(self) -> list[DiagnosticCatalogItem]:
        return list(DIAGNOSTIC_CATALOG)

    def _serialize(self, order: DiagnosticOrder) -> DiagnosticOrderRead:
        patient_name = None
        provider_name = None
        laboratory_name = None
        if order.patient and order.patient.user:
            patient_name = f"{order.patient.user.first_name} {order.patient.user.last_name}".strip()
        if order.provider and order.provider.user:
            provider_name = f"{order.provider.user.first_name} {order.provider.user.last_name}".strip()
        if order.laboratory:
            laboratory_name = order.laboratory.name
        expires = _as_aware(order.qr_expires_at)
        return DiagnosticOrderRead(
            id=order.id,
            order_number=order.order_number,
            qr_token=order.qr_token,
            qr_expires_at=expires,
            qr_expired=bool(expires and expires < _now()),
            checked_in_at=order.checked_in_at,
            visit_id=order.visit_id,
            patient_id=order.patient_id,
            provider_id=order.provider_id,
            laboratory_id=order.laboratory_id,
            patient_name=patient_name,
            provider_name=provider_name,
            laboratory_name=laboratory_name,
            status=order.status.value,
            priority=order.priority.value,
            notes=order.notes,
            ordered_at=order.ordered_at,
            tests=[DiagnosticTestRead.from_orm_test(t) for t in order.tests],
            created_at=order.created_at,
            updated_at=order.updated_at,
        )

    def _next_order_number(self) -> str:
        count = self.db.query(DiagnosticOrder).count()
        return f"ORD-{count + 1:05d}"

    def _order_options(self):
        return (
            joinedload(DiagnosticOrder.tests).joinedload(DiagnosticTest.report),
            joinedload(DiagnosticOrder.patient).joinedload(Patient.user),
            joinedload(DiagnosticOrder.provider).joinedload(Provider.user),
            joinedload(DiagnosticOrder.laboratory),
        )

    def _load_order(self, order_id: uuid.UUID) -> Optional[DiagnosticOrder]:
        return (
            self.db.query(DiagnosticOrder)
            .options(*self._order_options())
            .filter(DiagnosticOrder.id == order_id)
            .first()
        )

    def _notify(self, user_id: uuid.UUID, ntype: NotificationType, title: str, message: str, link: str | None = None) -> None:
        self.db.add(
            Notification(user_id=user_id, type=ntype, title=title, message=message, link=link)
        )

    def scoped_query(self, user: User):
        query = self.db.query(DiagnosticOrder)
        role = role_of(user)
        if role == RoleName.ADMIN:
            return query
        if role == RoleName.PROVIDER and user.provider_profile:
            return query.filter(DiagnosticOrder.provider_id == user.provider_profile.id)
        if role == RoleName.PATIENT and user.patient_profile:
            return query.filter(DiagnosticOrder.patient_id == user.patient_profile.id)
        if role == RoleName.LAB and user.lab_profile:
            return query.filter(DiagnosticOrder.laboratory_id == user.lab_profile.laboratory_id)
        return query.filter(DiagnosticOrder.id.is_(None))

    def list_orders(self, user: User, skip: int = 0, limit: int = 50) -> tuple[list[DiagnosticOrderRead], int]:
        query = self.scoped_query(user)
        total = query.count()
        orders = (
            query.options(*self._order_options())
            .order_by(DiagnosticOrder.ordered_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [self._serialize(o) for o in orders], total

    def get_order(self, order_id: uuid.UUID) -> Optional[DiagnosticOrder]:
        return self._load_order(order_id)

    def create_order(self, payload: DiagnosticOrderCreate, actor: User) -> DiagnosticOrderRead:
        if role_of(actor) not in {RoleName.PROVIDER, RoleName.ADMIN}:
            raise WorkflowError("Only providers can create diagnostic orders", 403)
        if not payload.tests:
            raise WorkflowError("At least one test is required")

        provider = actor.provider_profile
        if role_of(actor) == RoleName.ADMIN and payload.provider_id:
            provider = self.db.query(Provider).filter(Provider.id == payload.provider_id).first()
        if not provider:
            raise WorkflowError("No provider profile is linked to this account", 400)

        patient = self.db.query(Patient).options(joinedload(Patient.user)).filter(Patient.id == payload.patient_id).first()
        if not patient:
            raise WorkflowError("Patient not found", 404)

        laboratory_id = payload.laboratory_id
        if laboratory_id is None:
            lab = self.db.query(Laboratory).filter(Laboratory.is_active.is_(True)).first()
            if not lab:
                raise WorkflowError("No active laboratory is configured", 400)
            laboratory_id = lab.id
        else:
            lab = self.db.query(Laboratory).filter(Laboratory.id == laboratory_id).first()
            if not lab:
                raise WorkflowError("Laboratory not found", 404)

        settings = get_settings()
        order = DiagnosticOrder(
            order_number=self._next_order_number(),
            qr_token=secrets.token_urlsafe(24),
            qr_expires_at=_now() + timedelta(hours=settings.QR_EXPIRATION_HOURS),
            visit_id=payload.visit_id,
            patient_id=patient.id,
            provider_id=provider.id,
            laboratory_id=laboratory_id,
            priority=Priority(payload.priority),
            notes=payload.notes,
            status=OrderStatus.PENDING,
        )
        self.db.add(order)
        self.db.flush()

        for test in payload.tests:
            raw = (test.status or "ORDERED").upper()
            status = TestStatus.ORDERED if raw in {"PENDING", "SCHEDULED", "ORDERED"} else TestStatus(raw)
            self.db.add(
                DiagnosticTest(
                    diagnostic_order_id=order.id,
                    test_name=test.test_name,
                    test_code=test.test_code,
                    status=status,
                    scheduled_at=test.scheduled_at,
                )
            )

        patient.coordination_stage = "TESTS_PENDING"
        names = ", ".join(t.test_name for t in payload.tests)
        self._notify(
            patient.user_id,
            NotificationType.ORDER_CREATED,
            "Tests ordered",
            f"Your provider ordered: {names} (demo).",
            "/dashboard/patient#tests",
        )
        if provider.user_id:
            self._notify(
                provider.user_id,
                NotificationType.ORDER_CREATED,
                "Diagnostic order created",
                f"Order {order.order_number} created for {names} (demo).",
                "/dashboard/doctor#orders",
            )
        self.db.commit()
        return self._serialize(self._load_order(order.id))

    def update_order(self, order_id: uuid.UUID, payload: DiagnosticOrderUpdate) -> Optional[DiagnosticOrderRead]:
        order = self.get_order(order_id)
        if not order:
            return None
        data = payload.model_dump(exclude_unset=True)
        if "status" in data:
            order.status = OrderStatus(data["status"])
            del data["status"]
        if "priority" in data:
            order.priority = Priority(data["priority"])
            del data["priority"]
        for key, value in data.items():
            setattr(order, key, value)
        self.db.commit()
        return self._serialize(self.get_order(order_id))

    def delete_order(self, order_id: uuid.UUID) -> bool:
        order = self.get_order(order_id)
        if not order:
            return False
        self.db.delete(order)
        self.db.commit()
        return True

    def get_order_by_qr(self, token: str) -> DiagnosticOrder:
        order = (
            self.db.query(DiagnosticOrder)
            .options(*self._order_options())
            .filter(DiagnosticOrder.qr_token == token)
            .first()
        )
        if not order:
            raise WorkflowError("Invalid QR session token", 404)
        expires = _as_aware(order.qr_expires_at)
        if expires and expires < _now():
            raise WorkflowError("QR session token has expired", 410)
        return order

    def check_in_by_qr(self, token: str) -> DiagnosticOrderRead:
        order = self.get_order_by_qr(token)
        if order.checked_in_at is None:
            order.checked_in_at = _now()
        if order.status == OrderStatus.PENDING:
            order.status = OrderStatus.IN_PROGRESS
        for test in order.tests:
            if test.status in ORDERED_LIKE:
                test.status = TestStatus.CHECKED_IN
        if order.patient:
            order.patient.coordination_stage = "TESTS_PENDING"
            self._notify(
                order.patient.user_id,
                NotificationType.CHECK_IN,
                "Checked in at the lab",
                "Your laboratory visit check-in is complete (demo).",
                "/dashboard/patient#tests",
            )
        self.db.commit()
        return self._serialize(self.get_order_by_qr(token))

    def get_test(self, test_id: uuid.UUID) -> Optional[DiagnosticTest]:
        return (
            self.db.query(DiagnosticTest)
            .options(
                joinedload(DiagnosticTest.report),
                joinedload(DiagnosticTest.order).joinedload(DiagnosticOrder.patient).joinedload(Patient.user),
                joinedload(DiagnosticTest.order).joinedload(DiagnosticOrder.provider),
                joinedload(DiagnosticTest.order).joinedload(DiagnosticOrder.laboratory),
                joinedload(DiagnosticTest.order).joinedload(DiagnosticOrder.tests),
            )
            .filter(DiagnosticTest.id == test_id)
            .first()
        )

    def update_test_status(self, test_id: uuid.UUID, new_status: str) -> DiagnosticTestRead:
        test = self.get_test(test_id)
        if not test:
            raise WorkflowError("Test not found", 404)
        try:
            target = TestStatus(new_status.upper())
        except ValueError as exc:
            raise WorkflowError(f"Invalid status: {new_status}") from exc
        if target == TestStatus.REPORT_AVAILABLE:
            raise WorkflowError("Report status is set by uploading a report")
        allowed = TEST_TRANSITIONS.get(test.status, set())
        if target not in allowed:
            raise WorkflowError(f"Cannot change status from {test.status.value} to {target.value}")
        test.status = target
        if target == TestStatus.COMPLETED:
            test.completed_at = _now()
            if test.order and test.order.patient:
                self._notify(
                    test.order.patient.user_id,
                    NotificationType.TEST_COMPLETED,
                    "Test completed",
                    f"{test.test_name} is complete. A report will be uploaded soon (demo).",
                    "/dashboard/patient#tests",
                )
            if test.order:
                test.order.patient.coordination_stage = "REPORTS_PENDING"
        self._maybe_complete_order(test.order)
        self.db.commit()
        loaded = self.get_test(test_id)
        return DiagnosticTestRead.from_orm_test(loaded)

    def _maybe_complete_order(self, order: DiagnosticOrder | None) -> None:
        if not order:
            return
        remaining = [t for t in order.tests if t.status != TestStatus.CANCELLED]
        if remaining and all(t.status in {TestStatus.COMPLETED, TestStatus.REPORT_AVAILABLE} for t in remaining):
            order.status = OrderStatus.COMPLETED

    def upload_report(self, test_id: uuid.UUID, filename: str, content_type: str | None, data: bytes, actor: User) -> ReportRead:
        test = self.get_test(test_id)
        if not test or not test.order:
            raise WorkflowError("Test not found", 404)
        if test.status != TestStatus.COMPLETED:
            raise WorkflowError("Reports can only be uploaded after the test is COMPLETED")
        if test.report:
            raise WorkflowError("A report is already attached to this test")

        mime = (content_type or "").split(";")[0].strip().lower()
        ext = ALLOWED_REPORT_TYPES.get(mime)
        if ext is None:
            raise WorkflowError("Only PDF and image reports (JPEG, PNG, WebP) are accepted", 415)

        settings = get_settings()
        max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        if len(data) > max_bytes:
            raise WorkflowError(f"File exceeds the {settings.MAX_FILE_SIZE_MB} MB size limit", 413)
        if not data:
            raise WorkflowError("Uploaded file is empty")
        if not _content_matches_mime(mime, data):
            raise WorkflowError("Uploaded file content does not match the declared type", 415)

        safe_stem = "".join(ch for ch in Path(filename or "report").stem if ch.isalnum() or ch in {"-", "_"}) or "report"
        stored_name = f"{uuid.uuid4().hex}_{safe_stem}{ext}"
        upload_root = Path(settings.UPLOAD_DIR)
        if not upload_root.is_absolute():
            upload_root = Path(__file__).resolve().parents[2] / upload_root
        upload_root.mkdir(parents=True, exist_ok=True)
        stored_path = upload_root / stored_name
        stored_path.write_bytes(data)

        report = Report(
            diagnostic_test_id=test.id,
            patient_id=test.order.patient_id,
            laboratory_id=test.order.laboratory_id,
            file_name=f"{safe_stem}{ext}",
            file_path=str(stored_path),
            content_type=mime,
            file_size_bytes=len(data),
            status=ReportStatus.UPLOADED,
            summary=None,
        )
        self.db.add(report)
        test.status = TestStatus.REPORT_AVAILABLE
        test.completed_at = test.completed_at or _now()
        if test.order.patient:
            test.order.patient.coordination_stage = "DOCTOR_REVIEW"
            self._notify(
                test.order.patient.user_id,
                NotificationType.REPORT_READY,
                "Report available",
                f"Your {test.test_name} report is ready (demo).",
                "/dashboard/patient#tests",
            )
        if test.order.provider:
            self._notify(
                test.order.provider.user_id,
                NotificationType.REPORT_READY,
                "Lab report uploaded",
                f"{test.test_name} report is available for review (demo).",
                "/dashboard/doctor#orders",
            )
        self._maybe_complete_order(test.order)
        self.db.commit()
        self.db.refresh(report)
        return ReportRead.model_validate(report)
