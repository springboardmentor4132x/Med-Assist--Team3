from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models import HealthRiskAssessment, User
from app.services.health_risk_service import calculate_health_risk

router = APIRouter(
    prefix="/health-risk",
    tags=["Health Risk Calculation"],
)


@router.post("/calculate")
def calculate_risk(
    request: dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = calculate_health_risk(
        submission={"symptoms": request.get("symptoms", [])},
        medical_history=request.get("medical_history", {}),
        disease_prediction=request.get("disease_prediction", {}),
    )

    assessment = HealthRiskAssessment(
        user_id=current_user.id,
        risk_score=result["risk_score"],
        status=result["status"],
        contributing_factors=result["contributing_factors"],
        input_context=request,
    )

    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    result["assessment_id"] = assessment.id

    return result