"""Exercise Modules 1-5 together against the isolated test database."""
from fastapi.testclient import TestClient


def test_patient_history_prediction_risk_and_advisory_round_trip(client: TestClient):
    registration = client.post("/api/v1/auth/register", json={
        "full_name": "Integration Patient", "email": "integration@example.com",
        "password": "Integration@123", "role": "patient",
    })
    assert registration.status_code == 201
    headers = {"Authorization": "Bearer " + registration.json()["access_token"]}
    history = client.put("/api/v1/medical-history/me", headers=headers, json={
        "chronic_conditions": ["asthma"], "allergies": ["Penicillin"],
        "lifestyle_factors": {"smoking_status": "current"},
    })
    assert history.status_code == 200
    symptoms = [
        {"symptom_id": "cough", "severity": "moderate", "duration_days": 3},
        {"symptom_id": "high_fever", "severity": "moderate", "duration_days": 2},
    ]
    assessment = client.post("/api/v1/symptoms/submit", headers=headers, json={"symptoms": symptoms})
    assert assessment.status_code == 201
    assert assessment.json()["medical_history_context"]["chronic_conditions"] == ["asthma"]
    prediction = client.post("/api/v1/predictions/comprehensive", json={"symptoms": ["cough", "high_fever"]})
    assert prediction.status_code == 200
    pred = prediction.json()
    assert pred["model_information"]["clinical_validation"] is False
    assert pred["confidence"]["score_kind"] == "symptom_alignment_heuristic"
    risk = client.post("/api/v1/risk/categorize", headers=headers, json={
        "symptoms": symptoms, "disease_prediction": {
            "predicted_disease": pred["classification"]["predicted_disease"],
            "urgency_level": pred["classification"]["urgency_level"],
        },
    })
    assert risk.status_code == 200
    assert risk.json()["assessment_id"] is not None
    context = risk.json()["health_risk_calculation"]["population_context"]
    assert {row["id"] for row in context["indicators"]} == {"current_smoking", "current_asthma"}
    plan = client.post("/api/v1/recommendations/comprehensive", headers=headers, json={
        "predicted_disease": pred["classification"]["predicted_disease"],
        "disease_category": pred["classification"]["category"],
        "symptoms": ["cough", "high_fever"], "risk_category": risk.json()["risk_category"],
    })
    assert plan.status_code == 200
    assert plan.json()["plan_id"] is not None
    for key in ["healthcare", "preventive_care", "lifestyle_advice", "follow_up"]:
        assert plan.json()[key]
    assert "Penicillin" in str(plan.json()["healthcare"]["safety_precautions"])
    for path in ["/api/v1/symptoms/assessments/me", "/api/v1/risk/assessments/me", "/api/v1/recommendations/plans/me"]:
        response = client.get(path, headers=headers)
        assert response.status_code == 200
        assert len(response.json()) == 1
    public_reference = client.get("/api/v1/health-risk/reference/brfss")
    assert public_reference.status_code == 200
    assert len(public_reference.json()["indicators"]) == 6
    for bad in [[], [42], "cough", ["  "]]:
        assert client.post("/api/v1/health-risk/calculate", headers=headers, json={"symptoms": bad}).status_code == 422
