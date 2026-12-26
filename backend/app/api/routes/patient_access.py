"""Administrator approval and patient-owned access management."""

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_request_context, require_roles
from app.models import User, UserRole
from app.schemas.patient_access import (
    AccessStatus,
    PatientAccessRequest,
    PatientAccessSummary,
    ProviderApprovalRequest,
    ProviderGrantSummary,
    ProviderSummary,
)
from app.services.auth_service import RequestContext
from app.services.patient_access_service import (
    grant_patient_access,
    list_authorized_patients,
    list_patient_grants,
    list_providers,
    provider_is_approved,
    revoke_patient_access,
    set_provider_approval,
)


def private_response(response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Authorization"


router = APIRouter(
    prefix="/access", tags=["Patient Access"], dependencies=[Depends(private_response)]
)


@router.get("/status", response_model=AccessStatus)
def get_access_status(
    db: Session = Depends(get_db), actor: User = Depends(get_current_user)
):
    return AccessStatus(
        role=actor.role, provider_approved=provider_is_approved(db, actor.id)
    )


@router.get("/providers", response_model=list[ProviderSummary])
def get_providers(
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    return list_providers(db, limit, offset)


@router.put("/providers/{provider_id}", response_model=ProviderSummary)
def update_provider_approval(
    payload: ProviderApprovalRequest,
    provider_id: int = Path(gt=0),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.ADMIN)),
    context: RequestContext = Depends(get_request_context),
):
    return set_provider_approval(db, actor, provider_id, payload.approved, context)


@router.get("/grants", response_model=list[ProviderGrantSummary])
def get_grants(
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.PATIENT)),
):
    return list_patient_grants(db, actor, limit, offset)


@router.put("/grants", response_model=ProviderGrantSummary)
def grant_access(
    payload: PatientAccessRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.PATIENT)),
    context: RequestContext = Depends(get_request_context),
):
    return grant_patient_access(db, actor, str(payload.provider_email), context)


@router.delete("/grants/{provider_id}", status_code=204)
def revoke_access(
    provider_id: int = Path(gt=0),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.PATIENT)),
    context: RequestContext = Depends(get_request_context),
):
    revoke_patient_access(db, actor, provider_id, context)
    return Response(
        status_code=204,
        headers={"Cache-Control": "private, no-store", "Vary": "Authorization"},
    )


@router.get("/patients", response_model=list[PatientAccessSummary])
def get_patients(
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.DOCTOR, UserRole.CLINIC)),
):
    return list_authorized_patients(db, actor, limit, offset)
