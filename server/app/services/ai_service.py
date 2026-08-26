from __future__ import annotations

import json
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy.orm import Session, joinedload

from app.ai.authorization_assistant import authorization_assistance
from app.ai.config import active_embedding_name, active_llm_name, ai_settings
from app.ai.diagnostic_assistant import diagnostic_assistance
from app.ai.embeddings import get_embedding_provider
from app.ai.pipeline import ExplainableAIResult
from app.ai.prompts import RETRIEVE_PROMPT
from app.ai.providers import get_llm_provider
from app.ai.retrieval import ingest_text, retrieve, build_context
from app.ai.pipeline import wrap_result
from app.ai.summarizer import summarize_patient_timeline
from app.core.access import ensure_auth_access, ensure_order_access, ensure_patient_access, role_of
from app.core.permissions import RoleName
from app.models import (
    Authorization,
    DiagnosticOrder,
    InsurancePolicy,
    Patient,
    User,
)
from app.ai.vector_store import PGVECTOR_ENABLED, VECTOR_BACKEND, get_persistent_vector_store
from app.services.audit_service import AuditService


class AIService:
    def __init__(self, db: Session):
        self.db = db
        self.store = get_persistent_vector_store(db)
        self.settings = ai_settings()

    def status(self) -> dict[str, Any]:
        llm = get_llm_provider()
        embedder = get_embedding_provider()
        return {
            "configured_provider": self.settings.AI_PROVIDER,
            "active_provider": active_llm_name(),
            "model": llm.model,
            "configured_embedding_provider": self.settings.AI_EMBEDDING_PROVIDER,
            "active_embedding_provider": active_embedding_name(),
            "embedding_model": embedder.model,
            "advisory_only": True,
            "autonomous_decisions": False,
            "api_key_configured": bool(self.settings.AI_API_KEY),
            "vector_store": VECTOR_BACKEND,
            "pgvector": PGVECTOR_ENABLED,
        }

    def _audit(self, user: User, action: str, result: ExplainableAIResult, ip_address: str | None) -> None:
        AuditService(self.db).log(
            action=action,
            entity_type="ai",
            entity_id=result.audit_id,
            details=json.dumps(
                {
                    "feature": result.extra.get("feature"),
                    "status": "ok" if result.evidence_available or result.known_facts else "insufficient_evidence",
                    "confidence": result.confidence,
                    "provider": result.provider,
                    "model": result.model,
                    "source_ids": [source.source_id for source in result.sources if source.source_id][:20],
                    "source_types": sorted({source.source_type for source in result.sources}),
                }
            ),
            user=user,
            ip_address=ip_address,
        )

    def _index_payloads(self, payloads: list[dict[str, Any]]) -> None:
        for payload in payloads:
            text = (payload.get("content") or "").strip()
            if not text:
                continue
            ingest_text(
                self.store,
                text,
                title=payload["title"],
                source_type=payload["source_type"],
                source_id=payload.get("source_id"),
                extra_metadata=payload.get("extra_metadata") or {},
                chunk_size=self.settings.AI_CHUNK_SIZE,
                overlap=self.settings.AI_CHUNK_OVERLAP,
            )

    def index_patient_corpus(self, patient: Patient) -> list[str]:
        facts: list[str] = []
        payloads: list[dict[str, Any]] = []
        patient_id = str(patient.id)
        name = f"{patient.user.first_name} {patient.user.last_name}" if patient.user else "Demo patient"
        facts.append(f"Coordination stage: {patient.coordination_stage}")
        if patient.medical_history:
            facts.append(f"Recorded history note: {patient.medical_history}")

        for visit in patient.visits:
            facts.append(
                f"Visit {visit.visit_type} on {visit.visit_date.date() if visit.visit_date else 'unknown'} "
                f"status {visit.status.value if hasattr(visit.status, 'value') else visit.status}"
            )
            content = " ".join(filter(None, [visit.chief_complaint, visit.notes]))
            if content:
                payloads.append(
                    {
                        "title": f"Visit {visit.visit_type}",
                        "content": content,
                        "source_type": "visit",
                        "source_id": str(visit.id),
                        "extra_metadata": {"patient_id": patient_id},
                    }
                )

        for order in patient.diagnostic_orders:
            tests = ", ".join(test.test_name for test in order.tests)
            facts.append(f"Diagnostic order {order.order_number}: {tests or 'no tests'} ({order.status.value if hasattr(order.status, 'value') else order.status})")
            content = " ".join(filter(None, [order.notes, tests]))
            if content:
                payloads.append(
                    {
                        "title": f"Order {order.order_number}",
                        "content": content,
                        "source_type": "diagnostic_order",
                        "source_id": str(order.id),
                        "extra_metadata": {"patient_id": patient_id},
                    }
                )

        for report in patient.reports:
            facts.append(f"Report {report.file_name} status {report.status.value if hasattr(report.status, 'value') else report.status}")
            content = report.summary or report.file_name
            payloads.append(
                {
                    "title": report.file_name,
                    "content": content,
                    "source_type": "report",
                    "source_id": str(report.id),
                    "extra_metadata": {"patient_id": patient_id},
                }
            )

        for auth in patient.authorizations:
            facts.append(f"Authorization {auth.authorization_number} for {auth.procedure} is {auth.status.value if hasattr(auth.status, 'value') else auth.status}")
            evidence_text = " ".join(item.description for item in auth.evidence)
            content = " ".join(filter(None, [auth.procedure, auth.clinical_notes, evidence_text]))
            if content:
                payloads.append(
                    {
                        "title": f"Authorization {auth.authorization_number}",
                        "content": content,
                        "source_type": "authorization",
                        "source_id": str(auth.id),
                        "extra_metadata": {"patient_id": patient_id},
                    }
                )
        for policy in patient.insurance_policies:
            for section in policy.sections:
                payloads.append(
                    {
                        "title": section.title,
                        "content": " ".join(filter(None, [section.content, section.coverage_details])),
                        "source_type": "policy_section",
                        "source_id": str(section.id),
                        "extra_metadata": {"patient_id": patient_id},
                    }
                )

        if name:
            facts.insert(0, f"Demo patient record: {name}")
        self._index_payloads(payloads)
        return facts

    def _load_patient(self, patient_id: UUID) -> Patient:
        patient = (
            self.db.query(Patient)
            .options(
                joinedload(Patient.user),
                joinedload(Patient.visits),
                joinedload(Patient.diagnostic_orders).joinedload(DiagnosticOrder.tests),
                joinedload(Patient.reports),
                joinedload(Patient.authorizations).joinedload(Authorization.evidence),
                joinedload(Patient.insurance_policies).joinedload(InsurancePolicy.sections),
            )
            .filter(Patient.id == patient_id)
            .first()
        )
        if not patient:
            raise ValueError("Patient not found")
        return patient

    def _resolve_patient_id(self, user: User, patient_id: Optional[UUID]) -> UUID:
        if patient_id:
            return patient_id
        if role_of(user) == RoleName.PATIENT and user.patient_profile:
            return user.patient_profile.id
        raise ValueError("patient_id is required")

    def summarize_patient(
        self,
        user: User,
        *,
        patient_id: Optional[UUID],
        question: Optional[str],
        ip_address: Optional[str] = None,
    ) -> ExplainableAIResult:
        resolved = self._resolve_patient_id(user, patient_id)
        patient = self._load_patient(resolved)
        ensure_patient_access(user, patient)
        if role_of(user) not in {RoleName.PROVIDER, RoleName.ADMIN, RoleName.PATIENT}:
            from fastapi import HTTPException, status

            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        facts = self.index_patient_corpus(patient)
        audit_id = str(uuid4())
        result = summarize_patient_timeline(
            self.store,
            question=question or "Summarize this demo patient's care coordination timeline.",
            known_facts=facts,
            patient_id=str(patient.id),
            top_k=self.settings.AI_MAX_CHUNKS,
            audit_id=audit_id,
        )
        self._audit(user, "AI_SUMMARIZE_PATIENT", result, ip_address)
        return result

    def diagnostic_assistant(
        self,
        user: User,
        *,
        question: str,
        patient_id: Optional[UUID],
        diagnostic_order_id: Optional[UUID],
        documents: Optional[list[dict[str, str]]],
        ip_address: Optional[str] = None,
    ) -> ExplainableAIResult:
        facts: list[str] = []
        scoped_patient_id: str | None = None
        if diagnostic_order_id:
            order = (
                self.db.query(DiagnosticOrder)
                .options(joinedload(DiagnosticOrder.tests), joinedload(DiagnosticOrder.patient).joinedload(Patient.user))
                .filter(DiagnosticOrder.id == diagnostic_order_id)
                .first()
            )
            if not order:
                raise ValueError("Diagnostic order not found")
            ensure_order_access(user, order)
            facts.append(f"Order {order.order_number} status {order.status.value if hasattr(order.status, 'value') else order.status}")
            patient = self._load_patient(order.patient_id)
            facts.extend(self.index_patient_corpus(patient))
            scoped_patient_id = str(patient.id)
        elif patient_id:
            patient = self._load_patient(patient_id)
            ensure_patient_access(user, patient)
            facts.extend(self.index_patient_corpus(patient))
            scoped_patient_id = str(patient.id)
        if documents:
            for index, item in enumerate(documents):
                content = item.get("content") or item.get("text")
                if not content:
                    raise ValueError("Each document must include extractable text")
                ingest_text(
                    self.store,
                    content,
                    title=item.get("title") or f"Uploaded demo document {index + 1}",
                    source_type="synthetic_upload",
                    source_id=item.get("source_id") or str(uuid4()),
                    extra_metadata={"patient_id": scoped_patient_id} if scoped_patient_id else {},
                    chunk_size=self.settings.AI_CHUNK_SIZE,
                    overlap=self.settings.AI_CHUNK_OVERLAP,
                )
        if not facts and not documents:
            raise ValueError("Provide a diagnostic order, patient, or demo document")
        audit_id = str(uuid4())
        result = diagnostic_assistance(
            self.store,
            question=question,
            known_facts=facts,
            patient_id=scoped_patient_id,
            top_k=self.settings.AI_MAX_CHUNKS,
            audit_id=audit_id,
        )
        self._audit(user, "AI_DIAGNOSTIC_ASSISTANT", result, ip_address)
        return result

    def prior_authorization_assistant(
        self,
        user: User,
        *,
        authorization_id: UUID,
        question: Optional[str],
        ip_address: Optional[str] = None,
    ) -> ExplainableAIResult:
        auth = (
            self.db.query(Authorization)
            .options(
                joinedload(Authorization.evidence),
                joinedload(Authorization.documents),
                joinedload(Authorization.patient).joinedload(Patient.user),
            )
            .filter(Authorization.id == authorization_id)
            .first()
        )
        if not auth:
            raise ValueError("Authorization not found")
        ensure_auth_access(user, auth)
        patient = self._load_patient(auth.patient_id)
        facts = self.index_patient_corpus(patient)
        facts.append(f"Requested procedure: {auth.procedure}")
        if auth.clinical_notes:
            facts.append(f"Clinical notes: {auth.clinical_notes}")
        for document in auth.documents:
            facts.append(
                f"Required document {document.name}: {'provided' if document.is_provided else 'missing'}"
            )
        audit_id = str(uuid4())
        result = authorization_assistance(
            self.store,
            question=question
            or f"What evidence is present or missing for {auth.procedure}? Do not approve or deny.",
            known_facts=facts,
            patient_id=str(patient.id),
            top_k=self.settings.AI_MAX_CHUNKS,
            audit_id=audit_id,
        )
        self._audit(user, "AI_PRIOR_AUTHORIZATION_ASSISTANT", result, ip_address)
        return result

    def retrieve_documents(
        self,
        user: User,
        *,
        query: str,
        patient_id: Optional[UUID],
        documents: Optional[list[dict[str, str]]],
        top_k: int = 5,
        ip_address: Optional[str] = None,
    ) -> ExplainableAIResult:
        scoped_patient_id: str | None = None
        facts: list[str] = []
        if patient_id:
            patient = self._load_patient(patient_id)
            ensure_patient_access(user, patient)
            facts.extend(self.index_patient_corpus(patient))
            scoped_patient_id = str(patient.id)
        if documents:
            for index, item in enumerate(documents):
                content = item.get("content") or item.get("text")
                if not content:
                    raise ValueError("Each document must include extractable text")
                ingest_text(
                    self.store,
                    content,
                    title=item.get("title") or f"Demo document {index + 1}",
                    source_type="synthetic_upload",
                    source_id=item.get("source_id") or str(uuid4()),
                    extra_metadata={"patient_id": scoped_patient_id} if scoped_patient_id else {},
                    chunk_size=self.settings.AI_CHUNK_SIZE,
                    overlap=self.settings.AI_CHUNK_OVERLAP,
                )
        embedder = get_embedding_provider()
        llm = get_llm_provider()
        chunks = retrieve(
            self.store,
            query,
            top_k=top_k or self.settings.AI_MAX_CHUNKS,
            embedder=embedder,
            patient_id=scoped_patient_id,
        )
        context = build_context(chunks)
        generated = llm.generate(
            RETRIEVE_PROMPT.format(question=query, context=context or "None")
        )
        audit_id = str(uuid4())
        result = wrap_result(
            generated_response=generated,
            known_facts=facts,
            chunks=chunks,
            llm=llm,
            embedder=embedder,
            extra={"feature": "retrieve"},
            audit_id=audit_id,
        )
        self._audit(user, "AI_RETRIEVE", result, ip_address)
        return result
