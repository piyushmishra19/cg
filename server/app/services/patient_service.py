import uuid
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.core.access import role_of
from app.core.permissions import RoleName
from app.models import Patient, User
from app.schemas.patient import PatientCreate, PatientDirectoryItem, PatientRead, PatientUpdate


class PatientService:
    def __init__(self, db: Session):
        self.db = db

    def _to_directory(self, patient: Patient) -> PatientDirectoryItem:
        user = patient.user
        return PatientDirectoryItem(
            id=patient.id,
            user_id=patient.user_id,
            first_name=user.first_name if user else "",
            last_name=user.last_name if user else "",
            email=user.email if user else "",
            coordination_stage=patient.coordination_stage,
            date_of_birth=patient.date_of_birth,
        )

    def scoped_query(self, actor: User):
        query = self.db.query(Patient).options(joinedload(Patient.user))
        role = role_of(actor)
        if role == RoleName.PATIENT and actor.patient_profile:
            return query.filter(Patient.id == actor.patient_profile.id)
        return query

    def list_patients(self, actor: User, skip: int = 0, limit: int = 50) -> tuple[list[PatientDirectoryItem], int]:
        query = self.scoped_query(actor)
        total = query.count()
        patients = query.order_by(Patient.created_at.desc()).offset(skip).limit(limit).all()
        return [self._to_directory(p) for p in patients], total

    def get_patient(self, patient_id: uuid.UUID) -> Optional[Patient]:
        return self.db.query(Patient).options(joinedload(Patient.user)).filter(Patient.id == patient_id).first()

    def create_patient(self, payload: PatientCreate) -> PatientRead:
        patient = Patient(**payload.model_dump())
        self.db.add(patient)
        self.db.commit()
        self.db.refresh(patient)
        return PatientRead.model_validate(patient)

    def update_patient(self, patient_id: uuid.UUID, payload: PatientUpdate) -> Optional[PatientRead]:
        patient = self.get_patient(patient_id)
        if not patient:
            return None
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(patient, key, value)
        self.db.commit()
        self.db.refresh(patient)
        return PatientRead.model_validate(patient)

    def delete_patient(self, patient_id: uuid.UUID) -> bool:
        patient = self.get_patient(patient_id)
        if not patient:
            return False
        self.db.delete(patient)
        self.db.commit()
        return True
