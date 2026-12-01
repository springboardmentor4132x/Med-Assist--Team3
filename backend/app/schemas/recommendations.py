"""Pydantic schemas for Module 5: Treatment Recommendation & Healthcare Advisory Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


RiskCategoryInput = Literal["Low", "Moderate", "High", "Critical"]


class RecommendationRequest(BaseModel):
    """Unified input payload for Module 5 clinical recommendation endpoints."""

    predicted_disease: str | None = Field(
        default=None,
        description="Predicted disease name from Module 3 (e.g. 'Pneumonia', 'Diabetes')",
    )
    disease_category: str | None = Field(
        default=None,
        description="Clinical disease category fallback (e.g. 'Respiratory', 'Endocrine')",
    )
    symptoms: list[str] = Field(
        default_factory=list,
        description="Reported patient symptoms for symptom-specific supportive relief and red flags",
    )
    risk_category: str = Field(
        default="Moderate",
        description="Module 4 risk tier: Low, Moderate, High, or Critical",
    )
    severity_grade: str | None = Field(
        default=None,
        description="Module 4 severity grade (Minimal, Mild, Moderate, Severe, Critical)",
    )
    medical_history: dict[str, Any] | None = Field(
        default=None,
        description="Optional medical history override (auto-loaded from DB for authenticated patients)",
    )
    patient_age: int | None = Field(default=None, ge=0, le=125)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "predicted_disease": "Pneumonia",
                "disease_category": "Respiratory",
                "symptoms": ["high_fever", "cough_with_sputum", "breathlessness"],
                "risk_category": "High",
                "severity_grade": "Severe",
            }
        }
    )


class SafetyPrecautionItem(BaseModel):
    """Personalized allergy, medication, or chronic-condition safety warning."""

    severity: Literal["CRITICAL", "CAUTION", "INFO"]
    title: str
    detail: str
    source_context: str


class HealthcareRecommendationResult(BaseModel):
    """Component 1: Condition-specific healthcare & specialist advisory."""

    matched_profile: str
    recommended_specialist: str
    secondary_specialists: list[str]
    urgency_banner: str
    supportive_care_steps: list[str]
    symptom_targeted_relief: list[str]
    safety_precautions: list[SafetyPrecautionItem]
    clinical_disclaimer: str


class PreventiveCareResult(BaseModel):
    """Component 2: Preventive care, hygiene, screenings & vaccination suggestions."""

    matched_profile: str
    preventive_measures: list[str]
    recommended_screenings: list[str]
    vaccination_reminders: list[str]
    contagion_and_hygiene_precautions: list[str]


class LifestylePillarItem(BaseModel):
    """Structured lifestyle guidance item with rationale."""

    pillar: Literal["Nutrition & Hydration", "Physical Activity & Rest", "Sleep Hygiene", "Habit Modification"]
    recommendation: str
    rationale: str


class LifestyleAdviceResult(BaseModel):
    """Component 3: Tailored nutrition, rest, sleep, and habit-change advice."""

    matched_profile: str
    nutrition_and_hydration: list[str]
    activity_and_rest: list[str]
    personalized_habit_adjustments: list[LifestylePillarItem]
    things_to_avoid: list[str]


class FollowUpGuidanceResult(BaseModel):
    """Component 4: Risk-stratified follow-up timeline and 'When to Consult a Doctor' checklist."""

    follow_up_window: str
    urgency_level: str
    recommended_consultation_type: str
    when_to_consult_doctor: list[str]
    immediate_er_triggers: list[str]
    home_monitoring_checklist: list[str]
    questions_for_doctor: list[str]


class ComprehensiveRecommendationResponse(BaseModel):
    """Unified Module 5 Clinical Advisory & Treatment Plan combining Components 1–4."""

    plan_id: int | None = None
    condition_context: str
    risk_category: str
    healthcare: HealthcareRecommendationResult
    preventive_care: PreventiveCareResult
    lifestyle_advice: LifestyleAdviceResult
    follow_up: FollowUpGuidanceResult
    clinical_disclaimer: str
    generated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class SavedRecommendationPlanItem(BaseModel):
    """Saved treatment recommendation summary record for history views."""

    id: int
    user_id: int
    predicted_disease: str
    risk_category: str
    recommended_specialist: str
    follow_up_window: str
    created_at: str
