from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.health_risk_service import calculate_health_risk

router = APIRouter(
    prefix="/health-risk",
    tags=["Health Risk Calculation"],
)


class HealthRiskRequest(BaseModel):
    symptoms: list[Any] = Field(default_factory=list)
    medical_history: dict[str, Any] = Field(default_factory=dict)
    disease_prediction: dict[str, Any] = Field(default_factory=dict)


@router.post("/calculate")
def calculate_risk(request: HealthRiskRequest):
    submission = {"symptoms": request.symptoms}

    return calculate_health_risk(
        submission=submission,
        medical_history=request.medical_history,
        disease_prediction=request.disease_prediction,
    )