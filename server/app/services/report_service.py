import uuid
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.core.access import role_of
from app.core.permissions import RoleName
from app.models import DiagnosticOrder, DiagnosticTest, Report, ReportStatus, User
from app.schemas.report import ReportCreate, ReportRead, ReportUpdate


class ReportService:
    def __init__(self, db: Session):
        self.db = db

    def _options(self):
        return (
            joinedload(Report.diagnostic_test).joinedload(DiagnosticTest.order),
            joinedload(Report.patient),
            joinedload(Report.laboratory),
        )

    def scoped_query(self, user: User):
        query = self.db.query(Report)
        role = role_of(user)
        if role == RoleName.ADMIN:
            return query
        if role == RoleName.PATIENT and user.patient_profile:
            return query.filter(Report.patient_id == user.patient_profile.id)
        if role == RoleName.PROVIDER and user.provider_profile:
            return query.filter(
                Report.diagnostic_test.has(
                    DiagnosticTest.order.has(DiagnosticOrder.provider_id == user.provider_profile.id)
                )
            )
        if role == RoleName.LAB and user.lab_profile:
            return query.filter(Report.laboratory_id == user.lab_profile.laboratory_id)
        return query.filter(Report.id.is_(None))

    def list_reports(self, user: User, skip: int = 0, limit: int = 50) -> tuple[list[ReportRead], int]:
        query = self.scoped_query(user)
        total = query.count()
        reports = query.options(*self._options()).order_by(Report.uploaded_at.desc()).offset(skip).limit(limit).all()
        return [ReportRead.model_validate(r) for r in reports], total

    def get_report(self, report_id: uuid.UUID) -> Optional[Report]:
        return self.db.query(Report).options(*self._options()).filter(Report.id == report_id).first()

    def create_report(self, payload: ReportCreate) -> ReportRead:
        report = Report(
            diagnostic_test_id=payload.diagnostic_test_id,
            patient_id=payload.patient_id,
            laboratory_id=payload.laboratory_id,
            file_name=payload.file_name,
            file_path=payload.file_path,
            summary=payload.summary,
            status=ReportStatus(payload.status),
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return ReportRead.model_validate(report)

    def update_report(self, report_id: uuid.UUID, payload: ReportUpdate) -> Optional[ReportRead]:
        report = self.get_report(report_id)
        if not report:
            return None
        data = payload.model_dump(exclude_unset=True)
        if "status" in data:
            report.status = ReportStatus(data["status"])
            del data["status"]
        for key, value in data.items():
            setattr(report, key, value)
        self.db.commit()
        self.db.refresh(report)
        return ReportRead.model_validate(report)

    def delete_report(self, report_id: uuid.UUID) -> bool:
        report = self.get_report(report_id)
        if not report:
            return False
        self.db.delete(report)
        self.db.commit()
        return True
