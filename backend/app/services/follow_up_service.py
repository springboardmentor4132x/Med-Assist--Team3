"""Follow-Up Guidance & Unified Recommendation Engine for Module 5 (Component 4).

Provides risk-stratified 'When to Consult a Doctor' schedules, self-monitoring
checklists, unified Component 1–4 plan assembly, and DB history persistence.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.data.disease_dataset import DISEASE_PROFILES
from app.data.treatment_knowledge import resolve_advisory_profile
from app.models.recommendation_plan import RecommendationPlan
from app.schemas.recommendations import (
    ComprehensiveRecommendationResponse,
    FollowUpGuidanceResult,
    RecommendationRequest,
    SavedRecommendationPlanItem,
)
from app.services.healthcare_recommendation_service import (
    CLINICAL_DISCLAIMER,
    generate_healthcare_recommendations,
)
from app.services.lifestyle_service import generate_lifestyle_advice
from app.services.preventive_care_service import generate_preventive_care_suggestions

UNIVERSAL_ER_TRIGGERS = [
    "Chest pain, pressure, tightness, or pain radiating to left arm, jaw, or back",
    "Sudden facial droop, slurred speech, or one-sided limb weakness",
    "Severe difficulty breathing, blue/gray lips (cyanosis), or oxygen saturation < 90%",
    "Swelling of tongue/throat, confusion, fainting, vomiting blood, or uncontrolled bleeding",
]


def _infer_category(disease_name: str | None) -> str | None:
    if not disease_name:
        return None
    for key, prof in DISEASE_PROFILES.items():
        if key.lower() == disease_name.strip().lower():
            return prof["category"]
    return None


def generate_follow_up_guidance(
    request: RecommendationRequest,
) -> FollowUpGuidanceResult:
    """Generate Component 4 risk-stratified follow-up timeline and doctor consult triggers."""
    inferred_cat = request.disease_category or _infer_category(request.predicted_disease)
    matched_profile, profile = resolve_advisory_profile(
        predicted_disease=request.predicted_disease,
        disease_category=inferred_cat,
    )

    risk_upper = request.risk_category.strip().title()
    if risk_upper == "Critical":
        follow_up_window = "Immediate (< 15 minutes)"
        urgency_level = "CRITICAL_EMERGENCY"
        consult_type = "Emergency Department / Ambulance Dispatch (112 / 911 / 108)"
    elif risk_upper == "High":
        follow_up_window = "Same Day (Within 4–6 Hours)"
        urgency_level = "HIGH_URGENCY"
        consult_type = f"In-Person Urgent Clinic / {profile['specialist']} Evaluation"
    elif risk_upper == "Moderate":
        follow_up_window = "Within 24–48 Hours"
        urgency_level = "MODERATE_PRIORITY"
        consult_type = f"Scheduled Outpatient / Telehealth Consultation ({profile['specialist']})"
    else:
        follow_up_window = "Monitor 3–5 Days; Consult if Persistent Beyond 5–7 Days"
        urgency_level = "ROUTINE_MONITORING"
        consult_type = "Primary Care Telehealth or Routine Clinic Visit"

    when_to_consult = list(profile["when_to_consult"])
    if risk_upper in ("High", "Critical"):
        when_to_consult.insert(
            0,
            f"Consult urgently today regarding suspected {matched_profile} or high-risk symptom severity.",
        )

    questions_for_doctor = [
        f"What confirmatory laboratory or imaging tests are needed to rule in/out {matched_profile}?",
        "Which warning symptoms should prompt an immediate return to urgent or emergency care?",
        "Are any of my current medications or allergies unsafe with standard treatment options?",
        "When should we schedule a repeat clinical check to verify recovery?",
    ]

    return FollowUpGuidanceResult(
        follow_up_window=follow_up_window,
        urgency_level=urgency_level,
        recommended_consultation_type=consult_type,
        when_to_consult_doctor=when_to_consult,
        immediate_er_triggers=UNIVERSAL_ER_TRIGGERS,
        home_monitoring_checklist=list(profile["monitoring_checklist"]),
        questions_for_doctor=questions_for_doctor,
    )


def generate_comprehensive_recommendations(
    request: RecommendationRequest,
    medical_history: dict[str, Any] | None = None,
) -> ComprehensiveRecommendationResponse:
    """Assemble full Module 5 Advisory Plan across Components 1–4."""
    effective_history = medical_history if medical_history is not None else (request.medical_history or {})

    healthcare = generate_healthcare_recommendations(request, medical_history=effective_history)
    preventive = generate_preventive_care_suggestions(request, medical_history=effective_history)
    lifestyle = generate_lifestyle_advice(request, medical_history=effective_history)
    follow_up = generate_follow_up_guidance(request)

    return ComprehensiveRecommendationResponse(
        condition_context=healthcare.matched_profile,
        risk_category=request.risk_category.strip().title(),
        healthcare=healthcare,
        preventive_care=preventive,
        lifestyle_advice=lifestyle,
        follow_up=follow_up,
        clinical_disclaimer=CLINICAL_DISCLAIMER,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


def save_recommendation_plan(
    db: Session,
    user_id: int,
    response: ComprehensiveRecommendationResponse,
) -> int:
    """Persist generated Module 5 recommendation plan into recommendation_plans table."""
    record = RecommendationPlan(
        user_id=user_id,
        predicted_disease=response.condition_context,
        risk_category=response.risk_category,
        recommended_specialist=response.healthcare.recommended_specialist,
        follow_up_window=response.follow_up.follow_up_window,
        plan_payload=response.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record.id


def list_user_recommendation_plans(
    db: Session, user_id: int
) -> list[SavedRecommendationPlanItem]:
    """List saved Module 5 clinical advisory plans for a patient."""
    rows = db.scalars(
        select(RecommendationPlan)
        .where(RecommendationPlan.user_id == user_id)
        .order_by(desc(RecommendationPlan.created_at), desc(RecommendationPlan.id))
        .limit(20)
    ).all()

    return [
        SavedRecommendationPlanItem(
            id=r.id,
            user_id=r.user_id,
            predicted_disease=r.predicted_disease,
            risk_category=r.risk_category,
            recommended_specialist=r.recommended_specialist,
            follow_up_window=r.follow_up_window,
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]
