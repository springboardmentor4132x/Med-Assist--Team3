"""API routes for Module 5: Treatment Recommendation & Clinical Advisory Engine."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional, get_db
from app.data.treatment_knowledge import CONDITION_ADVISORY_MAP
from app.models.user import User, UserRole
from app.schemas.recommendations import (
    HealthcareRecommendationResult,
    LifestyleAdviceResult,
    PreventiveCareResult,
    RecommendationRequest,
)
from app.services.healthcare_recommendation_service import (
    generate_healthcare_recommendations,
)
from app.services.lifestyle_service import generate_lifestyle_advice
from app.services.preventive_care_service import (
    generate_preventive_care_suggestions,
)
from app.services.medical_history_service import get_or_initialize_history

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
