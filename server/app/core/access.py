from fastapi import HTTPException, status

from app.core.permissions import RoleName
from app.models import Authorization, DiagnosticOrder, Patient, Report, User


class WorkflowError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def role_of(user: User) -> RoleName:
    return RoleName(user.role.name.value if hasattr(user.role.name, "value") else str(user.role.name))


def forbid(message: str = "Insufficient permissions") -> None:
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=message)


def ensure_patient_access(user: User, patient: Patient) -> None:
    role = role_of(user)
    if role == RoleName.ADMIN:
        return
    if role == RoleName.PATIENT:
        if user.patient_profile and patient.id == user.patient_profile.id:
            return
        forbid("You can only access your own patient record")
    if role in {RoleName.PROVIDER, RoleName.LAB, RoleName.INSURER}:
        return
    forbid()


def ensure_order_access(user: User, order: DiagnosticOrder, *, write: bool = False) -> None:
    role = role_of(user)
    if role == RoleName.ADMIN:
        return
    if role == RoleName.INSURER:
        forbid("Insurer accounts cannot access diagnostic workflows")
    if role == RoleName.PROVIDER:
        if user.provider_profile and order.provider_id == user.provider_profile.id:
            return
        forbid("You can only access orders for your patients")
    if role == RoleName.PATIENT:
        if write:
            forbid("Patients cannot modify diagnostic orders")
        if user.patient_profile and order.patient_id == user.patient_profile.id:
            return
        forbid("You can only access your own diagnostic orders")
    if role == RoleName.LAB:
        if user.lab_profile and order.laboratory_id == user.lab_profile.laboratory_id:
            return
        forbid("You can only access orders assigned to your laboratory")
    forbid()


def ensure_report_access(user: User, report: Report, *, write: bool = False) -> None:
    role = role_of(user)
    if role == RoleName.ADMIN:
        return
    if role == RoleName.INSURER:
        forbid("Insurer accounts cannot access diagnostic reports")
    if role == RoleName.PATIENT:
        if write:
            forbid("Patients cannot modify reports")
        if user.patient_profile and report.patient_id == user.patient_profile.id:
            return
        forbid("You can only access your own reports")
    if role == RoleName.PROVIDER:
        if write:
            forbid("Providers cannot upload laboratory reports")
        provider = user.provider_profile
        order = report.diagnostic_test.order if report.diagnostic_test else None
        if provider and order and order.provider_id == provider.id:
            return
        forbid("You can only access reports for your patients")
    if role == RoleName.LAB:
        if user.lab_profile and report.laboratory_id == user.lab_profile.laboratory_id:
            return
        forbid("You can only access reports for your laboratory")
    forbid()


def ensure_auth_access(user: User, auth: Authorization, *, write: bool = False, decide: bool = False) -> None:
    role = role_of(user)
    if role == RoleName.ADMIN:
        return
    if role == RoleName.LAB:
        forbid("Laboratory accounts cannot access prior authorizations")
    if decide:
        if role != RoleName.INSURER:
            forbid("Only insurer reviewers can record authorization decisions")
        if user.insurer_profile and auth.insurer_id == user.insurer_profile.insurer_id:
            return
        forbid("You can only review authorizations assigned to your organization")
    if role == RoleName.PATIENT:
        if write:
            forbid("Patients cannot modify authorizations")
        if user.patient_profile and auth.patient_id == user.patient_profile.id:
            return
        forbid("You can only access your own authorizations")
    if role == RoleName.PROVIDER:
        if user.provider_profile and auth.provider_id == user.provider_profile.id:
            return
        forbid("You can only access authorizations you created")
    if role == RoleName.INSURER:
        if write:
            forbid("Insurers cannot edit provider authorization drafts")
        if user.insurer_profile and auth.insurer_id == user.insurer_profile.insurer_id:
            return
        forbid("You can only access authorizations assigned to your organization")
    forbid()
