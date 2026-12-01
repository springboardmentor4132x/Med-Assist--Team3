"""Pydantic schemas for Module 4 (Component 1): Symptom Severity Evaluation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SeverityIntensity = Literal["mild", "moderate", "severe"]
SeverityGrade = Literal["Minimal", "Mild", "Moderate", "Severe", "Critical"]


class SymptomSeverityInputItem(BaseModel):
    """Symptom entry with optional clinical intensity and duration."""

    symptom_id: str = Field(..., min_length=1, max_length=100, description="Symptom ID or name")
    severity: SeverityIntensity = Field(default="moderate", description="Subjective intensity")
    duration_days: int = Field(default=1, ge=1, le=365, description="Symptom duration in days")

    @field_validator("symptom_id")
    @classmethod
    def normalize_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("symptom_id must not be empty.")
        return cleaned


class SeverityEvaluationRequest(BaseModel):
    """Payload to evaluate clinical severity across reported symptoms."""

    symptoms: list[SymptomSeverityInputItem | str] = Field(
        ...,
        min_length=1,
        max_length=40,
        description="List of symptom strings or structured symptom severity entries",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symptoms": [
                    {"symptom_id": "chest_pain", "severity": "severe", "duration_days": 2},
                    {"symptom_id": "breathlessness", "severity": "moderate", "duration_days": 3},
                    {"symptom_id": "high_fever", "severity": "severe", "duration_days": 4},
                ]
            }
        }
    )


class SymptomSeverityDetail(BaseModel):
    """Per-symptom clinical severity breakdown."""

    symptom_id: str
    display_name: str
    system_category: str
    reported_intensity: SeverityIntensity
    duration_days: int
    clinical_weight: int = Field(ge=1, le=7, description="Standardized clinical severity weight (1-7)")
    intensity_multiplier: float
    duration_multiplier: float
    weighted_severity_score: float
    is_red_flag: bool


class OrganSystemBurden(BaseModel):
    """Aggregated severity burden grouped by physiological organ system."""

    system: str
    symptom_count: int
    cumulative_weight: int
    average_weight: float
    burden_level: Literal["Low", "Moderate", "High", "Critical"]


class SeverityEvaluationResponse(BaseModel):
    """Comprehensive clinical severity evaluation report."""

    overall_severity_score: float = Field(ge=0.0, le=100.0)
    severity_grade: SeverityGrade
    total_symptoms_evaluated: int
    total_clinical_weight: int
    max_symptom_weight: int
    average_symptom_weight: float
    red_flag_count: int
    symptom_details: list[SymptomSeverityDetail]
    organ_system_burdens: list[OrganSystemBurden]
    severity_summary: str
    evaluated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
