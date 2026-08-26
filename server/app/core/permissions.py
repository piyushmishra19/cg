from enum import Enum


class RoleName(str, Enum):
    PATIENT = "PATIENT"
    PROVIDER = "PROVIDER"
    LAB = "LAB"
    INSURER = "INSURER"
    ADMIN = "ADMIN"


ROLE_HIERARCHY = {
    RoleName.ADMIN: 5,
    RoleName.INSURER: 4,
    RoleName.PROVIDER: 3,
    RoleName.LAB: 3,
    RoleName.PATIENT: 1,
}


def role_in(roles: list[RoleName], allowed: list[RoleName]) -> bool:
    return any(role in allowed for role in roles)


PATIENT_READ_ROLES = [RoleName.PATIENT, RoleName.PROVIDER, RoleName.LAB, RoleName.INSURER, RoleName.ADMIN]
PATIENT_WRITE_ROLES = [RoleName.PROVIDER, RoleName.ADMIN]
ORDER_READ_ROLES = [RoleName.PROVIDER, RoleName.LAB, RoleName.PATIENT, RoleName.ADMIN]
ORDER_CREATE_ROLES = [RoleName.PROVIDER, RoleName.ADMIN]
ORDER_WRITE_ROLES = [RoleName.PROVIDER, RoleName.LAB, RoleName.ADMIN]
QR_ACCESS_ROLES = [RoleName.LAB, RoleName.ADMIN]
TEST_WORKFLOW_ROLES = [RoleName.LAB, RoleName.ADMIN]
REPORT_READ_ROLES = [RoleName.PROVIDER, RoleName.LAB, RoleName.PATIENT, RoleName.ADMIN]
REPORT_WRITE_ROLES = [RoleName.LAB, RoleName.ADMIN]
AUDIT_READ_ROLES = [RoleName.ADMIN]
AUTH_READ_ROLES = [RoleName.PROVIDER, RoleName.INSURER, RoleName.PATIENT, RoleName.ADMIN]
AUTH_CREATE_ROLES = [RoleName.PROVIDER, RoleName.ADMIN]
AUTH_WRITE_ROLES = [RoleName.PROVIDER, RoleName.ADMIN]
AUTH_DECIDE_ROLES = [RoleName.INSURER, RoleName.ADMIN]
NOTIFICATION_READ_ROLES = [RoleName.PATIENT, RoleName.PROVIDER, RoleName.LAB, RoleName.INSURER, RoleName.ADMIN]
AI_STATUS_ROLES = [RoleName.PATIENT, RoleName.PROVIDER, RoleName.LAB, RoleName.INSURER, RoleName.ADMIN]
AI_PROVIDER_FEATURE_ROLES = [RoleName.PROVIDER, RoleName.ADMIN]
AI_RETRIEVE_ROLES = [RoleName.PROVIDER, RoleName.ADMIN]
AI_SUMMARIZE_ROLES = [RoleName.PATIENT, RoleName.PROVIDER, RoleName.ADMIN]
