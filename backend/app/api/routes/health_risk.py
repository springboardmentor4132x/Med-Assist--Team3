
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.models import HealthRiskAssessment, User, UserRole
from app.services.health_risk_service import calculate_health_risk
from app.services.medical_history_service import get_or_initialize_history
from app.services.brfss_service import load_brfss_reference

router = APIRouter(
    prefix="/health-risk",
    tags=["Health Risk Calculation"],
)


class HealthRiskRequest(BaseModel):
    symptoms: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]] = Field(min_length=1, max_length=40)
    disease_prediction: dict[str, Any] = Field(default_factory=dict)


@router.get("/reference/brfss")
def get_population_reference():
    """Public survey reference data; no personal health records are exposed."""
    return load_brfss_reference()


@router.post("/calculate")
def calculate_risk(
    request: HealthRiskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
):
    # Fetch the authenticated patient's saved medical history.
    history = get_or_initialize_history(db, current_user.id)

    medical_history = {
        "blood_group": history.blood_group,
        "chronic_conditions": history.chronic_conditions or [],
        "allergies": history.allergies or [],
        "current_medications": history.current_medications or [],
        "past_surgeries": history.past_surgeries or [],
        "family_history": history.family_history or [],
        "lifestyle_factors": history.lifestyle_factors or {},
    }

    result = calculate_health_risk(
        submission={"symptoms": request.symptoms},
        medical_history=medical_history,
        disease_prediction=request.disease_prediction,
    )

    assessment = HealthRiskAssessment(
        user_id=current_user.id,
        risk_score=result["risk_score"],
        status=result["status"],
        contributing_factors=result["contributing_factors"],
        input_context={
            "symptoms": request.symptoms,
            "medical_history": medical_history,
            "disease_prediction": request.disease_prediction,
            "risk_method": result["method"],
            "brfss_reference_sha256": result["population_context"]["source_sha256"],
        },
    )

    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    result["assessment_id"] = assessment.id

    return result
