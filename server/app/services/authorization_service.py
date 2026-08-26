import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.core.access import WorkflowError, role_of
from app.core.permissions import RoleName
from app.models import (
    Authorization,
    AuthorizationDocument,
    AuthorizationEvidence,
    AuthorizationStatus,
    DiagnosticOrder,
    DiagnosticTest,
    InsurancePolicy,
    Insurer,
    InsurerStaff,
    Notification,
    NotificationType,
    Patient,
    Priority,
    Provider,
    Report,
    User,
    Visit,
)
from app.schemas.authorization import (
    AuthorizationCreate,
    AuthorizationEvidenceCreate,
    AuthorizationRead,
    AuthorizationUpdate,
    InsurerDirectoryItem,
    ProcedureCatalogItem,
    AuthorizationDocumentRead,
    AuthorizationEvidenceRead,
)

PROCEDURE_CATALOG = [
    ProcedureCatalogItem(code="MRI_LUMBAR", name="MRI Lumbar Spine", typical_cost=2400),
    ProcedureCatalogItem(code="CT_ABDOMEN", name="CT Abdomen with Contrast", typical_cost=1200),
    ProcedureCatalogItem(code="PT_12", name="Physical Therapy (12 sessions)", typical_cost=1800),
    ProcedureCatalogItem(code="CATH", name="Cardiac Catheterization", typical_cost=8500),
    ProcedureCatalogItem(code="ENDO_REFERRAL", name="Specialist Referral — Endocrinology", typical_cost=350),
]

EDITABLE_STATUSES = {AuthorizationStatus.DRAFT, AuthorizationStatus.DOCUMENTATION_REQUIRED}
SUBMITTABLE = {AuthorizationStatus.DRAFT, AuthorizationStatus.DOCUMENTATION_REQUIRED}
DECISION_STATUSES = {AuthorizationStatus.SUBMITTED, AuthorizationStatus.UNDER_REVIEW}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _full_name(user: User | None) -> str | None:
    if not user:
        return None
    return f"{user.first_name} {user.last_name}".strip()


class AuthorizationService:
    def __init__(self, db: Session):
        self.db = db

    def catalog(self) -> list[ProcedureCatalogItem]:
        return list(PROCEDURE_CATALOG)

    def list_insurers(self) -> list[InsurerDirectoryItem]:
        rows = self.db.query(Insurer).filter(Insurer.is_active.is_(True)).order_by(Insurer.name.asc()).all()
        return [InsurerDirectoryItem(id=row.id, name=row.name, code=row.code) for row in rows]

    def _auth_options(self):
        return (
            joinedload(Authorization.documents),
            joinedload(Authorization.evidence),
            joinedload(Authorization.patient).joinedload(Patient.user),
            joinedload(Authorization.provider).joinedload(Provider.user),
            joinedload(Authorization.insurer),
        )

    def _serialize(self, auth: Authorization) -> AuthorizationRead:
        return AuthorizationRead(
            id=auth.id,
            authorization_number=auth.authorization_number,
            patient_id=auth.patient_id,
            provider_id=auth.provider_id,
            insurer_id=auth.insurer_id,
            visit_id=auth.visit_id,
            patient_name=_full_name(auth.patient.user if auth.patient else None),
            provider_name=_full_name(auth.provider.user if auth.provider else None),
            insurer_name=auth.insurer.name if auth.insurer else None,
            procedure=auth.procedure,
            status=auth.status.value,
            priority=auth.priority.value,
            clinical_notes=auth.clinical_notes,
            estimated_cost=float(auth.estimated_cost) if auth.estimated_cost is not None else None,
            submitted_at=auth.submitted_at,
            decided_at=auth.decided_at,
            reviewed_at=auth.decided_at,
            reviewed_by_user_id=auth.reviewed_by_user_id,
            decision_notes=auth.decision_notes,
            documents=[AuthorizationDocumentRead.model_validate(d) for d in auth.documents],
            evidence=[AuthorizationEvidenceRead.model_validate(e) for e in auth.evidence],
            created_at=auth.created_at,
            updated_at=auth.updated_at,
        )

    def _next_auth_number(self) -> str:
        count = self.db.query(Authorization).count()
        return f"PA-{count + 1:05d}"

    def _notify(self, user_id: uuid.UUID, title: str, message: str, link: str | None = None) -> None:
        self.db.add(
            Notification(
                user_id=user_id,
                type=NotificationType.AUTHORIZATION_UPDATE,
                title=title,
                message=message,
                link=link,
            )
        )

    def _notify_insurer_staff(self, insurer_id: uuid.UUID, title: str, message: str) -> None:
        staff = self.db.query(InsurerStaff).filter(InsurerStaff.insurer_id == insurer_id).all()
        for member in staff:
            self._notify(member.user_id, title, message, "/dashboard/insurer#queue")

    def _provider_linked_to_patient(self, provider_id: uuid.UUID, patient_id: uuid.UUID) -> bool:
        visit = (
            self.db.query(Visit)
            .filter(Visit.provider_id == provider_id, Visit.patient_id == patient_id)
            .first()
        )
        if visit:
            return True
        order = (
            self.db.query(DiagnosticOrder)
            .filter(DiagnosticOrder.provider_id == provider_id, DiagnosticOrder.patient_id == patient_id)
            .first()
        )
        return order is not None

    def scoped_query(self, user: User, *, insurer_queue: bool = False):
        query = self.db.query(Authorization)
        role = role_of(user)
        if role == RoleName.ADMIN:
            pass
        elif role == RoleName.PROVIDER and user.provider_profile:
            query = query.filter(Authorization.provider_id == user.provider_profile.id)
        elif role == RoleName.PATIENT and user.patient_profile:
            query = query.filter(Authorization.patient_id == user.patient_profile.id)
        elif role == RoleName.INSURER and user.insurer_profile:
            query = query.filter(Authorization.insurer_id == user.insurer_profile.insurer_id)
            if insurer_queue:
                query = query.filter(Authorization.status != AuthorizationStatus.DRAFT)
        else:
            query = query.filter(Authorization.id.is_(None))
        return query

    def list_authorizations(
        self, user: User, skip: int = 0, limit: int = 50, *, insurer_queue: bool = False
    ) -> tuple[list[AuthorizationRead], int]:
        query = self.scoped_query(user, insurer_queue=insurer_queue)
        total = query.count()
        items = (
            query.options(*self._auth_options())
            .order_by(Authorization.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [self._serialize(a) for a in items], total

    def get_authorization(self, auth_id: uuid.UUID) -> Optional[Authorization]:
        return (
            self.db.query(Authorization)
            .options(*self._auth_options())
            .filter(Authorization.id == auth_id)
            .first()
        )

    def create_authorization(self, payload: AuthorizationCreate, actor: User) -> AuthorizationRead:
        if role_of(actor) not in {RoleName.PROVIDER, RoleName.ADMIN}:
            raise WorkflowError("Only providers can create prior authorizations", 403)
        if not (payload.procedure or "").strip():
            raise WorkflowError("Procedure/service is required")

        provider = actor.provider_profile
        if not provider:
            raise WorkflowError("No provider profile is linked to this account", 400)

        patient = self.db.query(Patient).options(joinedload(Patient.user)).filter(Patient.id == payload.patient_id).first()
        if not patient:
            raise WorkflowError("Patient not found", 404)
        if role_of(actor) == RoleName.PROVIDER and not self._provider_linked_to_patient(provider.id, patient.id):
            raise WorkflowError("You can only create authorizations for patients you treat", 403)

        insurer_id = payload.insurer_id
        if insurer_id is None:
            policy = (
                self.db.query(InsurancePolicy)
                .filter(InsurancePolicy.patient_id == patient.id, InsurancePolicy.is_primary.is_(True))
                .first()
            )
            if policy:
                insurer_id = policy.insurer_id
            else:
                insurer = self.db.query(Insurer).filter(Insurer.is_active.is_(True)).first()
                insurer_id = insurer.id if insurer else None
        else:
            insurer = self.db.query(Insurer).filter(Insurer.id == insurer_id).first()
            if not insurer:
                raise WorkflowError("Insurer not found", 404)
        if not insurer_id:
            raise WorkflowError("An insurer is required")

        auth = Authorization(
            authorization_number=self._next_auth_number(),
            patient_id=patient.id,
            provider_id=provider.id,
            insurer_id=insurer_id,
            visit_id=payload.visit_id,
            procedure=payload.procedure.strip(),
            priority=Priority(payload.priority),
            clinical_notes=payload.clinical_notes,
            estimated_cost=payload.estimated_cost,
            status=AuthorizationStatus.DRAFT,
        )
        self.db.add(auth)
        self.db.flush()

        for doc in payload.documents:
            self.db.add(AuthorizationDocument(authorization_id=auth.id, **doc.model_dump()))
        for ev in payload.evidence:
            self._add_evidence(auth, ev)

        self.db.commit()
        return self._serialize(self.get_authorization(auth.id))

    def update_authorization(self, auth_id: uuid.UUID, payload: AuthorizationUpdate) -> AuthorizationRead:
        auth = self.get_authorization(auth_id)
        if not auth:
            raise WorkflowError("Authorization not found", 404)
        if auth.status not in EDITABLE_STATUSES:
            raise WorkflowError("Only draft or documentation-required authorizations can be updated")
        data = payload.model_dump(exclude_unset=True)
        if "priority" in data and data["priority"] is not None:
            auth.priority = Priority(data.pop("priority"))
        if "procedure" in data and data["procedure"] is not None:
            procedure = data.pop("procedure").strip()
            if not procedure:
                raise WorkflowError("Procedure/service is required")
            auth.procedure = procedure
        for key, value in data.items():
            setattr(auth, key, value)
        self.db.commit()
        return self._serialize(self.get_authorization(auth_id))

    def delete_authorization(self, auth_id: uuid.UUID) -> bool:
        auth = self.get_authorization(auth_id)
        if not auth:
            return False
        if auth.status not in {AuthorizationStatus.DRAFT, AuthorizationStatus.CANCELLED}:
            raise WorkflowError("Only draft authorizations can be deleted")
        self.db.delete(auth)
        self.db.commit()
        return True

    def _add_evidence(self, auth: Authorization, payload: AuthorizationEvidenceCreate) -> AuthorizationEvidence:
        if payload.diagnostic_order_id:
            order = self.db.query(DiagnosticOrder).filter(DiagnosticOrder.id == payload.diagnostic_order_id).first()
            if not order:
                raise WorkflowError("Diagnostic order not found", 404)
            if order.patient_id != auth.patient_id:
                raise WorkflowError("Evidence must belong to the same patient")
        if payload.diagnostic_test_id:
            test = self.db.query(DiagnosticTest).filter(DiagnosticTest.id == payload.diagnostic_test_id).first()
            if not test:
                raise WorkflowError("Diagnostic test not found", 404)
        if payload.report_id:
            report = self.db.query(Report).filter(Report.id == payload.report_id).first()
            if not report:
                raise WorkflowError("Report not found", 404)
            if report.patient_id != auth.patient_id:
                raise WorkflowError("Evidence must belong to the same patient")
        if not (payload.description or "").strip():
            raise WorkflowError("Evidence description is required")
        evidence = AuthorizationEvidence(
            authorization_id=auth.id,
            evidence_type=payload.evidence_type,
            description=payload.description.strip(),
            source=payload.source,
            metadata_json=payload.metadata_json,
            diagnostic_order_id=payload.diagnostic_order_id,
            diagnostic_test_id=payload.diagnostic_test_id,
            report_id=payload.report_id,
        )
        self.db.add(evidence)
        return evidence

    def attach_evidence(self, auth_id: uuid.UUID, payload: AuthorizationEvidenceCreate) -> AuthorizationRead:
        auth = self.get_authorization(auth_id)
        if not auth:
            raise WorkflowError("Authorization not found", 404)
        if auth.status not in EDITABLE_STATUSES:
            raise WorkflowError("Evidence can only be attached to draft or documentation-required authorizations")
        self._add_evidence(auth, payload)
        self.db.commit()
        return self._serialize(self.get_authorization(auth_id))

    def submit(self, auth_id: uuid.UUID) -> AuthorizationRead:
        auth = self.get_authorization(auth_id)
        if not auth:
            raise WorkflowError("Authorization not found", 404)
        if auth.status not in SUBMITTABLE:
            raise WorkflowError("Authorization must be in DRAFT status to submit")
        if not (auth.procedure or "").strip():
            raise WorkflowError("Procedure/service is required")
        if not (auth.clinical_notes or "").strip():
            raise WorkflowError("Diagnosis/reason is required before submission")
        if not auth.patient_id or not self.db.query(Patient).filter(Patient.id == auth.patient_id).first():
            raise WorkflowError("Patient not found", 404)
        if not auth.provider_id or not self.db.query(Provider).filter(Provider.id == auth.provider_id).first():
            raise WorkflowError("Provider not found", 404)
        if not auth.insurer_id or not self.db.query(Insurer).filter(Insurer.id == auth.insurer_id).first():
            raise WorkflowError("Insurer not found", 404)

        auth.status = AuthorizationStatus.SUBMITTED
        auth.submitted_at = _now()
        self._notify_insurer_staff(
            auth.insurer_id,
            "Prior authorization submitted",
            f"{auth.authorization_number}: {auth.procedure} is ready for review (demo).",
        )
        self.db.commit()
        return self._serialize(self.get_authorization(auth_id))

    def start_review(self, auth_id: uuid.UUID, actor: User) -> AuthorizationRead:
        auth = self.get_authorization(auth_id)
        if not auth:
            raise WorkflowError("Authorization not found", 404)
        if auth.status == AuthorizationStatus.UNDER_REVIEW:
            return self._serialize(auth)
        if auth.status != AuthorizationStatus.SUBMITTED:
            raise WorkflowError(f"Cannot start review from {auth.status.value}")
        auth.status = AuthorizationStatus.UNDER_REVIEW
        auth.reviewed_by_user_id = actor.id
        self.db.commit()
        return self._serialize(self.get_authorization(auth_id))

    def _ensure_reviewable(self, auth: Authorization, actor: User) -> None:
        if auth.status == AuthorizationStatus.SUBMITTED:
            auth.status = AuthorizationStatus.UNDER_REVIEW
            auth.reviewed_by_user_id = actor.id
        if auth.status not in {AuthorizationStatus.UNDER_REVIEW}:
            raise WorkflowError(f"Cannot change status from {auth.status.value}")

    def approve(self, auth_id: uuid.UUID, actor: User, notes: str | None) -> AuthorizationRead:
        auth = self.get_authorization(auth_id)
        if not auth:
            raise WorkflowError("Authorization not found", 404)
        self._ensure_reviewable(auth, actor)
        auth.status = AuthorizationStatus.APPROVED
        auth.decided_at = _now()
        auth.reviewed_by_user_id = actor.id
        auth.decision_notes = notes
        if auth.patient:
            self._notify(
                auth.patient.user_id,
                "Authorization approved",
                f"{auth.authorization_number} for {auth.procedure} was approved (demo).",
                "/dashboard/patient#documents",
            )
        if auth.provider:
            self._notify(
                auth.provider.user_id,
                "Authorization approved",
                f"{auth.authorization_number} for {auth.procedure} was approved (demo).",
                "/dashboard/doctor#prior-auth",
            )
        self.db.commit()
        return self._serialize(self.get_authorization(auth_id))

    def deny(self, auth_id: uuid.UUID, actor: User, reason: str) -> AuthorizationRead:
        if not (reason or "").strip():
            raise WorkflowError("Denial requires a reason")
        auth = self.get_authorization(auth_id)
        if not auth:
            raise WorkflowError("Authorization not found", 404)
        self._ensure_reviewable(auth, actor)
        auth.status = AuthorizationStatus.DENIED
        auth.decided_at = _now()
        auth.reviewed_by_user_id = actor.id
        auth.decision_notes = reason.strip()
        if auth.patient:
            self._notify(
                auth.patient.user_id,
                "Authorization denied",
                f"{auth.authorization_number} for {auth.procedure} was denied (demo).",
                "/dashboard/patient#documents",
            )
        if auth.provider:
            self._notify(
                auth.provider.user_id,
                "Authorization denied",
                f"{auth.authorization_number} for {auth.procedure} was denied (demo).",
                "/dashboard/doctor#prior-auth",
            )
        self.db.commit()
        return self._serialize(self.get_authorization(auth_id))

    def request_info(self, auth_id: uuid.UUID, actor: User, message: str) -> AuthorizationRead:
        if not (message or "").strip():
            raise WorkflowError("A documentation request message is required")
        auth = self.get_authorization(auth_id)
        if not auth:
            raise WorkflowError("Authorization not found", 404)
        self._ensure_reviewable(auth, actor)
        auth.status = AuthorizationStatus.DOCUMENTATION_REQUIRED
        auth.reviewed_by_user_id = actor.id
        auth.decision_notes = message.strip()
        if auth.provider:
            self._notify(
                auth.provider.user_id,
                "Documentation required",
                f"{auth.authorization_number}: {message.strip()} (demo).",
                "/dashboard/doctor#prior-auth",
            )
        self.db.commit()
        return self._serialize(self.get_authorization(auth_id))
