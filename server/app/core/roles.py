from app.models import RoleName

FRONTEND_TO_BACKEND = {
    "PATIENT": RoleName.PATIENT,
    "DOCTOR": RoleName.PROVIDER,
    "PROVIDER": RoleName.PROVIDER,
    "DIAGNOSTIC_STAFF": RoleName.LAB,
    "LAB": RoleName.LAB,
    "PAYER_STAFF": RoleName.INSURER,
    "INSURER": RoleName.INSURER,
    "ADMIN": RoleName.ADMIN,
}


def parse_role(value: str) -> RoleName:
    key = value.strip().upper().replace("-", "_")
    role = FRONTEND_TO_BACKEND.get(key)
    if role is None:
        raise ValueError(f"Invalid role: {value}")
    return role
