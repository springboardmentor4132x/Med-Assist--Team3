from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_risk_calculation():
    response = client.post(
        "/api/v1/health-risk/calculate",
        json={
            "symptoms": ["fever", "cough"],
            "medical_history": {
                "chronic_conditions": ["asthma"]
            },
            "disease_prediction": {
                "predicted_disease": "Common Cold"
            }
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["risk_score"] is None
    assert data["status"] == "calculation_pending_validation"
    assert len(data["contributing_factors"]) >= 2