from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.ai.errors import AIProviderError
from app.api.deps import get_client_ip, require_roles
from app.core.permissions import (
    AI_PROVIDER_FEATURE_ROLES,
    AI_RETRIEVE_ROLES,
    AI_STATUS_ROLES,
    AI_SUMMARIZE_ROLES,
    AUTH_READ_ROLES,
)
from app.db.session import get_db
from app.models import User
from app.schemas.ai import (
    AIResponseRead,
    DiagnosticAssistantRequest,
    PriorAuthorizationAssistantRequest,
    RetrieveRequest,
    SummarizePatientRequest,
)
from app.schemas.auth import ApiResponse
from app.services.ai_service import AIService

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _serialize(result) -> AIResponseRead:
    payload = result.to_dict()
    extra = payload.pop("extra", {}) or {}
    payload.update(
        {
            "findings": extra.get("findings"),
            "missing_information": extra.get("missing_information"),
            "follow_up_questions": extra.get("follow_up_questions"),
            "evidence_found": extra.get("evidence_found"),
            "evidence_missing": extra.get("evidence_missing"),
            "questions_for_provider": extra.get("questions_for_provider"),
            "decision": extra.get("decision"),
        }
    )
    return AIResponseRead.model_validate(payload)


def _map_ai_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ValueError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    if isinstance(exc, AIProviderError):
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    raise exc


@router.get("/status")
def ai_status(
    current_user: Annotated[User, Depends(require_roles(*AI_STATUS_ROLES))],
    db: Annotated[Session, Depends(get_db)],
):
    return ApiResponse(success=True, data=AIService(db).status())


@router.post("/summarize-patient", response_model=ApiResponse[AIResponseRead])
def summarize_patient(
    payload: SummarizePatientRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AI_SUMMARIZE_ROLES))],
):
    try:
        result = AIService(db).summarize_patient(
            current_user,
            patient_id=payload.patient_id,
            question=payload.question,
            ip_address=get_client_ip(request),
        )
        return ApiResponse(success=True, data=_serialize(result))
    except (ValueError, AIProviderError) as exc:
        raise _map_ai_error(exc)


@router.post("/diagnostic-assistant", response_model=ApiResponse[AIResponseRead])
def diagnostic_assistant(
    payload: DiagnosticAssistantRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AI_PROVIDER_FEATURE_ROLES))],
):
    try:
        documents = [item.model_dump() for item in payload.documents] if payload.documents else None
        result = AIService(db).diagnostic_assistant(
            current_user,
            question=payload.question,
            patient_id=payload.patient_id,
            diagnostic_order_id=payload.diagnostic_order_id,
            documents=documents,
            ip_address=get_client_ip(request),
        )
        return ApiResponse(success=True, data=_serialize(result))
    except (ValueError, AIProviderError) as exc:
        raise _map_ai_error(exc)


@router.post("/prior-authorization-assistant", response_model=ApiResponse[AIResponseRead])
def prior_authorization_assistant(
    payload: PriorAuthorizationAssistantRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AUTH_READ_ROLES))],
):
    try:
        result = AIService(db).prior_authorization_assistant(
            current_user,
            authorization_id=payload.authorization_id,
            question=payload.question,
            ip_address=get_client_ip(request),
        )
        return ApiResponse(success=True, data=_serialize(result))
    except (ValueError, AIProviderError) as exc:
        raise _map_ai_error(exc)


@router.post("/retrieve", response_model=ApiResponse[AIResponseRead])
def retrieve_documents(
    payload: RetrieveRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(*AI_RETRIEVE_ROLES))],
):
    try:
        documents = [item.model_dump() for item in payload.documents] if payload.documents else None
        result = AIService(db).retrieve_documents(
            current_user,
            query=payload.query,
            patient_id=payload.patient_id,
            documents=documents,
            top_k=payload.top_k,
            ip_address=get_client_ip(request),
        )
        return ApiResponse(success=True, data=_serialize(result))
    except (ValueError, AIProviderError) as exc:
        raise _map_ai_error(exc)
