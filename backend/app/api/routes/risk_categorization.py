"""API routes for Module 4 (Component 4): Unified Risk Categorization."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional, get_db, require_roles
from app.models.user import User, UserRole
from app.schemas.risk_categorization import (
    RiskCategorizationRequest,
    RiskCategorizationResponse,
    SavedRiskAssessmentItem,
)
from app.services.medical_history_service import get_or_initialize_history
from app.services.patient_access_service import authorize_patient
from app.services.risk_categorization_service import (
    categorize_patient_risk,
    list_user_risk_assessments,
    save_categorized_assessment,
)

router = APIRouter(prefix="/risk", tags=["Risk Categorization"])


@router.post(
    "/categorize",
    response_model=RiskCategorizationResponse,
    status_code=status.HTTP_200_OK,
    summary="Perform unified Module 4 Risk Categorization (Severity + Health Risk + Emergency Triage)",
    description=(
        "Integrates standardized symptom severity evaluation, baseline chronic/lifestyle risk score, "
        "acute emergency red-flag checks, and Module 3 disease urgency into Low/Moderate/High/Critical risk tiers."
    ),
)
def categorize_risk_endpoint(
    payload: RiskCategorizationRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> RiskCategorizationResponse:
    if current_user is not None and current_user.role != UserRole.PATIENT.value:
        raise HTTPException(403, "Personal assessments require a patient account. Use Patient Records to review an authorized patient.")
    if not payload.symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one symptom must be provided for risk categorization.",
        )

    medical_history = dict(payload.medical_history or {})
    if current_user is not None and current_user.role == UserRole.PATIENT.value:
        history_rec = get_or_initialize_history(db, current_user.id)
        db_history = {
            "blood_group": history_rec.blood_group,
            "chronic_conditions": history_rec.chronic_conditions or [],
            "allergies": history_rec.allergies or [],
            "current_medications": history_rec.current_medications or [],
            "past_surgeries": history_rec.past_surgeries or [],
            "family_history": history_rec.family_history or [],
            "lifestyle_factors": history_rec.lifestyle_factors or {},
        }
        # Merge saved medical history with any request-provided overrides
        for key, val in db_history.items():
            if key not in medical_history or not medical_history[key]:
                medical_history[key] = val

    result = categorize_patient_risk(payload, medical_history=medical_history)

    if current_user is not None:
        assessment_id = save_categorized_assessment(
            db=db,
            user_id=current_user.id,
            request=payload,
            response=result,
            medical_history=medical_history,
        )
        result.assessment_id = assessment_id

    return result


@router.get(
    "/assessments/me",
    response_model=list[SavedRiskAssessmentItem],
    summary="List saved health risk assessments for the signed-in user",
)
def get_my_risk_assessments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> list[SavedRiskAssessmentItem]:
    return list_user_risk_assessments(db, current_user.id)


@router.get(
    "/assessments/patient/{patient_id}",
    response_model=list[SavedRiskAssessmentItem],
    summary="Clinician RBAC endpoint to view a patient's risk assessment history",
)
def get_patient_risk_assessments(
    patient_id: int,
    db: Session = Depends(get_db),
    _clinician: User = Depends(
        require_roles(UserRole.DOCTOR, UserRole.CLINIC, UserRole.ADMIN)
    ),
) -> list[SavedRiskAssessmentItem]:
    authorize_patient(db, _clinician, patient_id)
    return list_user_risk_assessments(db, patient_id)
