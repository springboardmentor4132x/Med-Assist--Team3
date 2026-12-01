
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HealthRiskAssessment, User
from app.services.health_risk_service import calculate_health_risk

def test_health_risk_requires_authentication(client: TestClient) -> None:
    response = client.post(
        "/api/v1/health-risk/calculate",
        json={"symptoms": ["fever", "cough"]},
    )

    assert response.status_code == 401


def test_health_risk_calculation_and_database_save(
    client: TestClient,
    db_session: Session,
) -> None:
    # Log in using the existing seeded patient account.
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "patient@medassist.ai",
            "password": "Patient@123",
        },
    )

    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    # Get the authenticated patient's ID.
    patient = db_session.scalar(
        select(User).where(User.email == "patient@medassist.ai")
    )
    assert patient is not None

    # Submit a health risk assessment.
    response = client.post(
        "/api/v1/health-risk/calculate",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "symptoms": ["fever", "cough"],
            "medical_history": {
                "chronic_conditions": ["asthma"],
                "family_history": ["diabetes"],
            },
            "disease_prediction": {
                "predicted_disease": "Common Cold",
            },
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["risk_score"] == 10
    assert data["status"] == "provisional"
    assert data["risk_category"] == "Low"
    assert len(data["contributing_factors"]) >= 1
    assert data["assessment_id"] is not None

    # Verify that the assessment was saved for the logged-in patient.
    assessment = db_session.scalar(
    select(HealthRiskAssessment).where(
        HealthRiskAssessment.id == data["assessment_id"]
    )
)

    assert assessment is not None
    assert assessment.user_id == patient.id
    assert assessment.risk_score == 10
    assert assessment.status == "provisional"
    assert assessment.input_context["symptoms"] == ["fever", "cough"]



def test_health_risk_scoring_with_all_factors() -> None:
    result = calculate_health_risk(
        submission={
            "symptoms": ["fever", "cough"],
        },
        medical_history={
            "chronic_conditions": ["asthma"],
            "family_history": ["diabetes"],
            "lifestyle_factors": {
                "smoking_status": "current",
                "alcohol_consumption": "heavy",
                "physical_activity": "sedentary",
            },
        },
    )

    assert result["risk_score"] == 45
    assert result["risk_category"] == "Moderate"
    assert result["status"] == "provisional"
    assert len(result["contributing_factors"]) == 4