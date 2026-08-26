from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pathlib import Path
from uuid import UUID
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user, require_roles
from app.core.access import ensure_auth_access, ensure_order_access, ensure_patient_access, ensure_report_access
from app.core.permissions import (
    AUDIT_READ_ROLES,
    AUTH_CREATE_ROLES,
    AUTH_DECIDE_ROLES,
    AUTH_READ_ROLES,
    AUTH_WRITE_ROLES,
    NOTIFICATION_READ_ROLES,
    ORDER_CREATE_ROLES,
    ORDER_READ_ROLES,
    ORDER_WRITE_ROLES,
    PATIENT_READ_ROLES,
    PATIENT_WRITE_ROLES,
    QR_ACCESS_ROLES,
    REPORT_READ_ROLES,
    REPORT_WRITE_ROLES,
    TEST_WORKFLOW_ROLES,
    RoleName,
)
from app.db.session import engine, get_db
from app.models import User
from app.schemas.auth import ApiResponse, LoginRequest, RegisterRequest, TokenResponse, UserRead
from app.schemas.authorization import (
    AuthorizationCreate,
    AuthorizationDecisionRequest,
    AuthorizationDenyRequest,
    AuthorizationEvidenceCreate,
    AuthorizationRead,
    AuthorizationRequestInfo,
    AuthorizationUpdate,
    InsurerDirectoryItem,
    ProcedureCatalogItem,
)
from app.schemas.dashboard import DashboardResponse
from app.schemas.diagnostic import (
    AuditLogRead,
    DiagnosticCatalogItem,
    DiagnosticOrderCreate,
    DiagnosticOrderRead,
    DiagnosticOrderUpdate,
    DiagnosticTestRead,
    DiagnosticTestStatusUpdate,
)
from app.schemas.notification import NotificationCreate, NotificationRead
from app.schemas.patient import PatientCreate, PatientRead, PatientUpdate
from app.schemas.report import ReportCreate, ReportRead, ReportUpdate
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.authorization_service import AuthorizationService
from app.services.dashboard_service import DashboardService
from app.services.diagnostic_service import DiagnosticOrderService
from app.services.notification_service import NotificationService
from app.services.patient_service import PatientService
from app.services.report_service import ReportService

router = APIRouter(prefix="/api")


def _paginated(items: list, total: int, page: int, page_size: int) -> dict:
    total_pages = (total + page_size - 1) // page_size if page_size else 1
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/health")
def health_check():
    db_ok = False
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False
    return {
        "success": True,
        "data": {"status": "ok" if db_ok else "degraded", "service": "caregate-api", "database": db_ok},
    }


@router.get("/dashboard", response_model=ApiResponse[DashboardResponse])
def get_dashboard(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    data = DashboardService(db).get_dashboard(current_user)
    return ApiResponse(success=True, data=data)


@router.post("/auth/login", response_model=ApiResponse[TokenResponse])
def login(payload: LoginRequest, request: Request, db: Annotated[Session, Depends(get_db)]):
    try:
        result = AuthService(db).login(payload.email, payload.password)
        AuditService(db).log(
            action="LOGIN",
            entity_type="user",
            entity_id=str(result.user.id),
            user=db.query(User).filter(User.id == result.user.id).first(),
            ip_address=get_client_ip(request),
        )
        return ApiResponse(success=True, data=result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))


@router.post("/auth/register", response_model=ApiResponse[TokenResponse])
def register(payload: RegisterRequest, request: Request, db: Annotated[Session, Depends(get_db)]):
    try:
        result = AuthService(db).register(payload)
        AuditService(db).log(
            action="REGISTER",
            entity_type="user",
            entity_id=str(result.user.id),
            user=db.query(User).filter(User.id == result.user.id).first(),
            ip_address=get_client_ip(request),
        )
        return ApiResponse(success=True, data=result, message="Registration successful")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/auth/me", response_model=ApiResponse[UserRead])
def me(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    user = AuthService(db).get_user(current_user.id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return ApiResponse(success=True, data=user)


@router.get("/patients", response_model=ApiResponse[dict])
def list_patients(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*PATIENT_READ_ROLES))],
    page: int = 1,
    page_size: int = 20,
):
    skip = max(page - 1, 0) * page_size
    items, total = PatientService(db).list_patients(current_user, skip=skip, limit=page_size)
    return ApiResponse(success=True, data=_paginated(items, total, page, page_size))


@router.get("/patients/{patient_id}", response_model=ApiResponse[PatientRead])
def get_patient(
    patient_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*PATIENT_READ_ROLES))],
):
    from uuid import UUID

    patient = PatientService(db).get_patient(UUID(patient_id))
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    ensure_patient_access(current_user, patient)
    return ApiResponse(success=True, data=PatientRead.model_validate(patient))


@router.post("/patients", response_model=ApiResponse[PatientRead], status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*PATIENT_WRITE_ROLES))],
):
    patient = PatientService(db).create_patient(payload)
    AuditService(db).log(action="CREATE", entity_type="patient", entity_id=str(patient.id), user=current_user)
    return ApiResponse(success=True, data=patient)


@router.patch("/patients/{patient_id}", response_model=ApiResponse[PatientRead])
def update_patient(
    patient_id: str,
    payload: PatientUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*PATIENT_WRITE_ROLES))],
):
    from uuid import UUID

    patient = PatientService(db).update_patient(UUID(patient_id), payload)
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    AuditService(db).log(action="UPDATE", entity_type="patient", entity_id=patient_id, user=current_user)
    return ApiResponse(success=True, data=patient)


@router.delete("/patients/{patient_id}", response_model=ApiResponse[dict])
def delete_patient(
    patient_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(RoleName.ADMIN))],
):
    from uuid import UUID

    deleted = PatientService(db).delete_patient(UUID(patient_id))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    AuditService(db).log(action="DELETE", entity_type="patient", entity_id=patient_id, user=current_user)
    return ApiResponse(success=True, data={"deleted": True})


@router.get("/diagnostic-catalog", response_model=ApiResponse[list[DiagnosticCatalogItem]])
def diagnostic_catalog(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*ORDER_CREATE_ROLES, RoleName.LAB))],
):
    return ApiResponse(success=True, data=DiagnosticOrderService(db).catalog())


@router.get("/diagnostic-orders", response_model=ApiResponse[dict])
def list_orders(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*ORDER_READ_ROLES))],
    page: int = 1,
    page_size: int = 20,
):
    skip = max(page - 1, 0) * page_size
    items, total = DiagnosticOrderService(db).list_orders(current_user, skip=skip, limit=page_size)
    return ApiResponse(success=True, data=_paginated(items, total, page, page_size))


@router.get("/diagnostic-orders/by-qr/{token}", response_model=ApiResponse[DiagnosticOrderRead])
def get_order_by_qr(
    token: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*QR_ACCESS_ROLES))],
):
    service = DiagnosticOrderService(db)
    order = service.get_order_by_qr(token)
    ensure_order_access(current_user, order)
    return ApiResponse(success=True, data=service._serialize(order))


@router.post("/diagnostic-orders/by-qr/{token}/check-in", response_model=ApiResponse[DiagnosticOrderRead])
def check_in_by_qr(
    token: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*QR_ACCESS_ROLES))],
):
    service = DiagnosticOrderService(db)
    order = service.get_order_by_qr(token)
    ensure_order_access(current_user, order, write=True)
    result = service.check_in_by_qr(token)
    AuditService(db).log(
        action="CHECK_IN",
        entity_type="diagnostic_order",
        entity_id=str(result.id),
        user=current_user,
    )
    return ApiResponse(success=True, data=result)


@router.get("/diagnostic-orders/{order_id}", response_model=ApiResponse[DiagnosticOrderRead])
def get_order(
    order_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*ORDER_READ_ROLES))],
):
    service = DiagnosticOrderService(db)
    order = service.get_order(UUID(order_id))
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_order_access(current_user, order)
    return ApiResponse(success=True, data=service._serialize(order))


@router.post("/diagnostic-orders", response_model=ApiResponse[DiagnosticOrderRead], status_code=status.HTTP_201_CREATED)
def create_order(
    payload: DiagnosticOrderCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*ORDER_CREATE_ROLES))],
):
    order = DiagnosticOrderService(db).create_order(payload, current_user)
    AuditService(db).log(
        action="CREATE",
        entity_type="diagnostic_order",
        entity_id=str(order.id),
        details=f"Created {order.order_number} with {len(order.tests)} tests",
        user=current_user,
    )
    return ApiResponse(success=True, data=order)


@router.patch("/diagnostic-orders/{order_id}", response_model=ApiResponse[DiagnosticOrderRead])
def update_order(
    order_id: str,
    payload: DiagnosticOrderUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*ORDER_WRITE_ROLES))],
):
    service = DiagnosticOrderService(db)
    existing = service.get_order(UUID(order_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_order_access(current_user, existing, write=True)
    order = service.update_order(UUID(order_id), payload)
    AuditService(db).log(action="UPDATE", entity_type="diagnostic_order", entity_id=order_id, user=current_user)
    return ApiResponse(success=True, data=order)


@router.delete("/diagnostic-orders/{order_id}", response_model=ApiResponse[dict])
def delete_order(
    order_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(RoleName.ADMIN, RoleName.PROVIDER))],
):
    service = DiagnosticOrderService(db)
    existing = service.get_order(UUID(order_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_order_access(current_user, existing, write=True)
    deleted = service.delete_order(UUID(order_id))
    AuditService(db).log(action="DELETE", entity_type="diagnostic_order", entity_id=order_id, user=current_user)
    return ApiResponse(success=True, data={"deleted": deleted})


@router.patch("/diagnostic-tests/{test_id}/status", response_model=ApiResponse[DiagnosticTestRead])
def update_test_status(
    test_id: str,
    payload: DiagnosticTestStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*TEST_WORKFLOW_ROLES))],
):
    service = DiagnosticOrderService(db)
    test = service.get_test(UUID(test_id))
    if not test or not test.order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test not found")
    ensure_order_access(current_user, test.order, write=True)
    updated = service.update_test_status(UUID(test_id), payload.status)
    AuditService(db).log(
        action="UPDATE_STATUS",
        entity_type="diagnostic_test",
        entity_id=test_id,
        details=f"Status set to {updated.status}",
        user=current_user,
    )
    return ApiResponse(success=True, data=updated)


@router.post("/diagnostic-tests/{test_id}/report", response_model=ApiResponse[ReportRead], status_code=status.HTTP_201_CREATED)
def upload_test_report(
    test_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*REPORT_WRITE_ROLES))],
    file: UploadFile = File(...),
):
    service = DiagnosticOrderService(db)
    test = service.get_test(UUID(test_id))
    if not test or not test.order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test not found")
    ensure_order_access(current_user, test.order, write=True)
    contents = file.file.read()
    report = service.upload_report(
        UUID(test_id),
        file.filename or "report",
        file.content_type,
        contents,
        current_user,
    )
    AuditService(db).log(
        action="UPLOAD",
        entity_type="report",
        entity_id=str(report.id),
        details=f"Uploaded {report.file_name} for test {test_id}",
        user=current_user,
    )
    return ApiResponse(success=True, data=report)


@router.get("/reports", response_model=ApiResponse[dict])
def list_reports(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*REPORT_READ_ROLES))],
    page: int = 1,
    page_size: int = 20,
):
    skip = max(page - 1, 0) * page_size
    items, total = ReportService(db).list_reports(current_user, skip=skip, limit=page_size)
    return ApiResponse(success=True, data=_paginated(items, total, page, page_size))


@router.get("/reports/{report_id}/file")
def download_report_file(
    report_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*REPORT_READ_ROLES))],
):
    report = ReportService(db).get_report(UUID(report_id))
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    ensure_report_access(current_user, report)
    if not report.file_path or not Path(report.file_path).is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file is not available")
    return FileResponse(
        path=report.file_path,
        media_type=report.content_type or "application/octet-stream",
        filename=report.file_name,
    )


@router.get("/reports/{report_id}", response_model=ApiResponse[ReportRead])
def get_report(
    report_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*REPORT_READ_ROLES))],
):
    report = ReportService(db).get_report(UUID(report_id))
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    ensure_report_access(current_user, report)
    return ApiResponse(success=True, data=ReportRead.model_validate(report))


@router.post("/reports", response_model=ApiResponse[ReportRead], status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*REPORT_WRITE_ROLES))],
):
    report = ReportService(db).create_report(payload)
    AuditService(db).log(action="CREATE", entity_type="report", entity_id=str(report.id), user=current_user)
    return ApiResponse(success=True, data=report)


@router.patch("/reports/{report_id}", response_model=ApiResponse[ReportRead])
def update_report(
    report_id: str,
    payload: ReportUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*REPORT_WRITE_ROLES))],
):
    report = ReportService(db).get_report(UUID(report_id))
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    ensure_report_access(current_user, report, write=True)
    updated = ReportService(db).update_report(UUID(report_id), payload)
    AuditService(db).log(action="UPDATE", entity_type="report", entity_id=report_id, user=current_user)
    return ApiResponse(success=True, data=updated)


@router.delete("/reports/{report_id}", response_model=ApiResponse[dict])
def delete_report(
    report_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(RoleName.ADMIN, RoleName.LAB))],
):
    report = ReportService(db).get_report(UUID(report_id))
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    ensure_report_access(current_user, report, write=True)
    deleted = ReportService(db).delete_report(UUID(report_id))
    AuditService(db).log(action="DELETE", entity_type="report", entity_id=report_id, user=current_user)
    return ApiResponse(success=True, data={"deleted": deleted})


@router.get("/audit-logs", response_model=ApiResponse[dict])
def list_audit_logs(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUDIT_READ_ROLES))],
    page: int = 1,
    page_size: int = 50,
):
    skip = max(page - 1, 0) * page_size
    logs, total = AuditService(db).list_logs(skip=skip, limit=page_size)
    items = [AuditLogRead.model_validate(log) for log in logs]
    return ApiResponse(success=True, data=_paginated(items, total, page, page_size))


@router.get("/authorizations", response_model=ApiResponse[dict])
def list_authorizations(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_READ_ROLES))],
    page: int = 1,
    page_size: int = 20,
):
    skip = max(page - 1, 0) * page_size
    items, total = AuthorizationService(db).list_authorizations(current_user, skip=skip, limit=page_size)
    return ApiResponse(success=True, data=_paginated(items, total, page, page_size))


@router.get("/authorization-catalog", response_model=ApiResponse[list[ProcedureCatalogItem]])
def authorization_catalog(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_CREATE_ROLES, RoleName.INSURER))],
):
    return ApiResponse(success=True, data=AuthorizationService(db).catalog())


@router.get("/insurers", response_model=ApiResponse[list[InsurerDirectoryItem]])
def list_insurers(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_READ_ROLES))],
):
    return ApiResponse(success=True, data=AuthorizationService(db).list_insurers())


@router.get("/authorizations/{auth_id}", response_model=ApiResponse[AuthorizationRead])
def get_authorization(
    auth_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_READ_ROLES))],
):
    service = AuthorizationService(db)
    auth = service.get_authorization(UUID(auth_id))
    if not auth:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, auth)
    return ApiResponse(success=True, data=service._serialize(auth))


@router.post("/authorizations", response_model=ApiResponse[AuthorizationRead], status_code=status.HTTP_201_CREATED)
def create_authorization(
    payload: AuthorizationCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_CREATE_ROLES))],
):
    auth = AuthorizationService(db).create_authorization(payload, current_user)
    AuditService(db).log(
        action="AUTHORIZATION_CREATED",
        entity_type="authorization",
        entity_id=str(auth.id),
        details=auth.authorization_number,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)


@router.patch("/authorizations/{auth_id}", response_model=ApiResponse[AuthorizationRead])
def update_authorization(
    auth_id: str,
    payload: AuthorizationUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_WRITE_ROLES))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, write=True)
    auth = service.update_authorization(UUID(auth_id), payload)
    AuditService(db).log(
        action="AUTHORIZATION_UPDATED",
        entity_type="authorization",
        entity_id=auth_id,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)


@router.post("/authorizations/{auth_id}/evidence", response_model=ApiResponse[AuthorizationRead])
def attach_authorization_evidence(
    auth_id: str,
    payload: AuthorizationEvidenceCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_WRITE_ROLES))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, write=True)
    auth = service.attach_evidence(UUID(auth_id), payload)
    AuditService(db).log(
        action="AUTHORIZATION_EVIDENCE_ATTACHED",
        entity_type="authorization",
        entity_id=auth_id,
        details=payload.evidence_type,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)


@router.post("/authorizations/{auth_id}/submit", response_model=ApiResponse[AuthorizationRead])
def submit_authorization(
    auth_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_WRITE_ROLES))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, write=True)
    auth = service.submit(UUID(auth_id))
    AuditService(db).log(
        action="AUTHORIZATION_SUBMITTED",
        entity_type="authorization",
        entity_id=auth_id,
        details=auth.authorization_number,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)


@router.delete("/authorizations/{auth_id}", response_model=ApiResponse[dict])
def delete_authorization(
    auth_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(RoleName.ADMIN, RoleName.PROVIDER))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, write=True)
    deleted = service.delete_authorization(UUID(auth_id))
    AuditService(db).log(action="DELETE", entity_type="authorization", entity_id=auth_id, user=current_user)
    return ApiResponse(success=True, data={"deleted": deleted})


@router.get("/insurer/authorizations", response_model=ApiResponse[dict])
def insurer_list_authorizations(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_DECIDE_ROLES))],
    page: int = 1,
    page_size: int = 20,
):
    skip = max(page - 1, 0) * page_size
    items, total = AuthorizationService(db).list_authorizations(
        current_user, skip=skip, limit=page_size, insurer_queue=True
    )
    return ApiResponse(success=True, data=_paginated(items, total, page, page_size))


@router.get("/insurer/authorizations/{auth_id}", response_model=ApiResponse[AuthorizationRead])
def insurer_get_authorization(
    auth_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_DECIDE_ROLES))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing)
    if existing.status.value == "SUBMITTED":
        auth = service.start_review(UUID(auth_id), current_user)
        AuditService(db).log(
            action="AUTHORIZATION_REVIEW_STARTED",
            entity_type="authorization",
            entity_id=auth_id,
            user=current_user,
        )
        return ApiResponse(success=True, data=auth)
    return ApiResponse(success=True, data=service._serialize(existing))


@router.post("/insurer/authorizations/{auth_id}/review", response_model=ApiResponse[AuthorizationRead])
def insurer_start_review(
    auth_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_DECIDE_ROLES))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, decide=True)
    auth = service.start_review(UUID(auth_id), current_user)
    AuditService(db).log(
        action="AUTHORIZATION_REVIEW_STARTED",
        entity_type="authorization",
        entity_id=auth_id,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)


@router.post("/insurer/authorizations/{auth_id}/approve", response_model=ApiResponse[AuthorizationRead])
def insurer_approve(
    auth_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_DECIDE_ROLES))],
    payload: AuthorizationDecisionRequest = AuthorizationDecisionRequest(),
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, decide=True)
    auth = service.approve(UUID(auth_id), current_user, payload.notes)
    AuditService(db).log(
        action="AUTHORIZATION_APPROVED",
        entity_type="authorization",
        entity_id=auth_id,
        details=payload.notes,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)


@router.post("/insurer/authorizations/{auth_id}/deny", response_model=ApiResponse[AuthorizationRead])
def insurer_deny(
    auth_id: str,
    payload: AuthorizationDenyRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_DECIDE_ROLES))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, decide=True)
    auth = service.deny(UUID(auth_id), current_user, payload.reason)
    AuditService(db).log(
        action="AUTHORIZATION_DENIED",
        entity_type="authorization",
        entity_id=auth_id,
        details=payload.reason,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)


@router.post("/insurer/authorizations/{auth_id}/request-info", response_model=ApiResponse[AuthorizationRead])
def insurer_request_info(
    auth_id: str,
    payload: AuthorizationRequestInfo,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_DECIDE_ROLES))],
):
    service = AuthorizationService(db)
    existing = service.get_authorization(UUID(auth_id))
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found")
    ensure_auth_access(current_user, existing, decide=True)
    auth = service.request_info(UUID(auth_id), current_user, payload.message)
    AuditService(db).log(
        action="AUTHORIZATION_DOCUMENTATION_REQUESTED",
        entity_type="authorization",
        entity_id=auth_id,
        details=payload.message,
        user=current_user,
    )
    return ApiResponse(success=True, data=auth)

@router.get("/notifications", response_model=ApiResponse[dict])
def list_notifications(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*NOTIFICATION_READ_ROLES))],
    page: int = 1,
    page_size: int = 20,
):
    skip = max(page - 1, 0) * page_size
    items, total = NotificationService(db).list_for_user(current_user.id, skip=skip, limit=page_size)
    return ApiResponse(success=True, data=_paginated(items, total, page, page_size))


@router.post("/notifications", response_model=ApiResponse[NotificationRead], status_code=status.HTTP_201_CREATED)
def create_notification(
    payload: NotificationCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(RoleName.ADMIN, RoleName.PROVIDER, RoleName.INSURER))],
):
    notification = NotificationService(db).create(payload)
    AuditService(db).log(action="CREATE", entity_type="notification", entity_id=str(notification.id), user=current_user)
    return ApiResponse(success=True, data=notification)


@router.patch("/notifications/{notification_id}/read", response_model=ApiResponse[NotificationRead])
def mark_notification_read(
    notification_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    from uuid import UUID

    notification = NotificationService(db).mark_read(UUID(notification_id), current_user.id)
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    return ApiResponse(success=True, data=notification)
