"""API routes for Module 5: Treatment Recommendation & Clinical Advisory Engine."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    get_current_user_optional,
    get_db,
    require_roles,
)
from app.data.treatment_knowledge import CONDITION_ADVISORY_MAP
from app.models.user import User, UserRole
from app.schemas.recommendations import (
    ComprehensiveRecommendationResponse,
    FollowUpGuidanceResult,
    HealthcareRecommendationResult,
    LifestyleAdviceResult,
    PreventiveCareResult,
    RecommendationRequest,
    SavedRecommendationPlanItem,
)
from app.services.follow_up_service import (
    generate_comprehensive_recommendations,
    generate_follow_up_guidance,
    list_user_recommendation_plans,
    save_recommendation_plan,
)
from app.services.healthcare_recommendation_service import (
    generate_healthcare_recommendations,
)
from app.services.lifestyle_service import generate_lifestyle_advice
from app.services.preventive_care_service import (
    generate_preventive_care_suggestions,
)
from app.services.medical_history_service import get_or_initialize_history
from app.services.patient_access_service import authorize_patient

router = APIRouter(prefix="/recommendations", tags=["Treatment Recommendations"])


def _load_effective_history(
    payload: RecommendationRequest,
    db: Session,
    current_user: User | None,
) -> dict[str, Any]:
    """Merge persisted DB medical history (for logged-in patients) with request overrides."""
    merged = dict(payload.medical_history or {})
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
        for key, val in db_history.items():
            if key not in merged or not merged[key]:
                merged[key] = val
    return merged


@router.post(
    "/healthcare",
    response_model=HealthcareRecommendationResult,
    status_code=status.HTTP_200_OK,
    summary="Generate clinical healthcare recommendations & allergy safety precautions",
    description=(
        "Produces condition-specific supportive care, recommended clinical specialist referrals, "
        "symptom-targeted relief, and allergy/medication contraindication warnings."
    ),
)
def get_healthcare_recommendations(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> HealthcareRecommendationResult:
    history = _load_effective_history(payload, db, current_user)
    return generate_healthcare_recommendations(payload, medical_history=history)


@router.post(
    "/preventive-care",
    response_model=PreventiveCareResult,
    status_code=status.HTTP_200_OK,
    summary="Generate preventive care, screenings, vaccinations & hygiene guidance",
)
def get_preventive_care_suggestions(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> PreventiveCareResult:
    history = _load_effective_history(payload, db, current_user)
    return generate_preventive_care_suggestions(payload, medical_history=history)


@router.post(
    "/lifestyle",
    response_model=LifestyleAdviceResult,
    status_code=status.HTTP_200_OK,
    summary="Generate personalized nutrition, physical activity, sleep, and habit advice",
)
def get_lifestyle_advice(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> LifestyleAdviceResult:
    history = _load_effective_history(payload, db, current_user)
    return generate_lifestyle_advice(payload, medical_history=history)


@router.post(
    "/follow-up",
    response_model=FollowUpGuidanceResult,
    status_code=status.HTTP_200_OK,
    summary="Generate risk-stratified follow-up timeline and 'When to Consult a Doctor' triggers",
)
def get_follow_up_guidance(
    payload: RecommendationRequest,
) -> FollowUpGuidanceResult:
    return generate_follow_up_guidance(payload)


@router.post(
    "/comprehensive",
    response_model=ComprehensiveRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate complete clinical treatment, preventive, lifestyle & follow-up advisory plan",
)
def get_comprehensive_recommendations(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
) -> ComprehensiveRecommendationResponse:
    if current_user is not None and current_user.role != UserRole.PATIENT.value:
        raise HTTPException(403, "Personal care plans require a patient account. Use Patient Records to review an authorized patient.")
    history = _load_effective_history(payload, db, current_user)
    plan = generate_comprehensive_recommendations(payload, medical_history=history)

    if current_user is not None:
        plan_id = save_recommendation_plan(db=db, user_id=current_user.id, response=plan)
        plan.plan_id = plan_id

    return plan


@router.get(
    "/plans/me",
    response_model=list[SavedRecommendationPlanItem],
    summary="List saved clinical recommendation plans for the authenticated user",
)
def get_my_recommendation_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> list[SavedRecommendationPlanItem]:
    return list_user_recommendation_plans(db, current_user.id)


@router.get(
    "/plans/patient/{patient_id}",
    response_model=list[SavedRecommendationPlanItem],
    summary="Clinician RBAC endpoint to view a patient's saved recommendation plans",
)
def get_patient_recommendation_plans(
    patient_id: int,
    db: Session = Depends(get_db),
    _clinician: User = Depends(
        require_roles(UserRole.DOCTOR, UserRole.CLINIC, UserRole.ADMIN)
    ),
) -> list[SavedRecommendationPlanItem]:
    authorize_patient(db, _clinician, patient_id)
    return list_user_recommendation_plans(db, patient_id)


@router.get(
    "/specialties",
    summary="List supported clinical conditions and recommended medical specialties",
)
def list_clinical_specialties() -> dict[str, Any]:
    return {
        "total_conditions_covered": len(CONDITION_ADVISORY_MAP),
        "specialties": {
            condition: prof["specialist"]
            for condition, prof in CONDITION_ADVISORY_MAP.items()
        },
    }
