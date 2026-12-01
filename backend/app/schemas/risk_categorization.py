"""Pydantic schemas for Module 4 (Component 4): Unified Risk Categorization."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.emergency import EmergencyAssessmentResponse, VitalSignsInput
from app.schemas.severity import SeverityEvaluationResponse, SymptomSeverityInputItem

RiskCategoryTier = Literal["Low", "Moderate", "High", "Critical"]


class RiskCategorizationRequest(BaseModel):
    """Unified payload combining symptoms, optional vitals, history, and predicted disease."""

    symptoms: list[SymptomSeverityInputItem | str] = Field(
        ...,
        min_length=1,
        max_length=40,
        description="Reported symptoms (plain IDs/names or detailed intensity/duration objects)",
    )
    vitals: VitalSignsInput | None = Field(
        default=None, description="Optional patient vital signs"
    )
    patient_age: int | None = Field(
        default=None, ge=0, le=125, description="Optional patient age in years"
    )
    medical_history: dict[str, Any] | None = Field(
        default=None,
        description="Optional medical history override (auto-loaded for authenticated patients)",
    )
    disease_prediction: dict[str, Any] | None = Field(
        default=None,
        description="Optional Module 3 prediction output for diagnostic urgency weighting",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symptoms": [
                    {"symptom_id": "high_fever", "severity": "severe", "duration_days": 4},
                    {"symptom_id": "cough", "severity": "moderate", "duration_days": 4},
                    {"symptom_id": "breathlessness", "severity": "moderate", "duration_days": 2},
                ],
                "vitals": {"temperature": 39.2, "spo2": 94.0, "heart_rate": 104},
                "disease_prediction": {
                    "predicted_disease": "Pneumonia",
                    "urgency_level": "high",
                    "probability_percent": 78.5,
                },
            }
        }
    )


class RiskDomainBreakdown(BaseModel):
    """Contribution of an individual clinical risk domain to the composite score."""

    domain: str
    raw_score: float = Field(ge=0.0, le=100.0)
    weight_percent: int
    weighted_contribution: float
    status: str
    summary: str


class RiskCategorizationResponse(BaseModel):
    """Complete Module 4 Risk Assessment & Categorization output."""

    assessment_id: int | None = None
    risk_category: RiskCategoryTier
    composite_risk_score: float = Field(ge=0.0, le=100.0)
    care_priority: str
    response_window: str
    recommended_care_setting: str
    escalation_triggered: bool
    escalation_reason: str | None = None
    severity_evaluation: SeverityEvaluationResponse
    health_risk_calculation: dict[str, Any]
    emergency_assessment: EmergencyAssessmentResponse
    domain_breakdown: list[RiskDomainBreakdown]
    preventive_next_steps: list[str]
    categorization_summary: str
    assessed_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class SavedRiskAssessmentItem(BaseModel):
    """Persisted patient health risk assessment summary record."""

    id: int
    user_id: int
    risk_score: int | None
    risk_category: str
    status: str
    contributing_factors: list[dict[str, Any]]
    created_at: str
