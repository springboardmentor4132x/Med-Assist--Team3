"""Automated tests for Module 5 (Component 1: Healthcare Recommendations)."""

from fastapi.testclient import TestClient

from app.schemas.recommendations import RecommendationRequest
from app.services.healthcare_recommendation_service import (
    generate_healthcare_recommendations,
)


def test_healthcare_recommendation_pneumonia_and_allergies() -> None:
    req = RecommendationRequest(
        predicted_disease="Pneumonia",
        symptoms=["high_fever", "cough_with_sputum", "breathlessness"],
        risk_category="High",
        medical_history={
            "allergies": ["Penicillin"],
            "chronic_conditions": ["Hypertension"],
            "current_medications": [{"name": "Amlodipine", "dosage": "5mg"}],
        },
    )
    res = generate_healthcare_recommendations(req)
    assert res.matched_profile == "Pneumonia"
    assert "Pulmonologist" in res.recommended_specialist
    assert "HIGH CLINICAL URGENCY" in res.urgency_banner
    assert len(res.supportive_care_steps) >= 2
    assert len(res.symptom_targeted_relief) >= 1
    titles = " ".join(p.title for p in res.safety_precautions)
    assert "Penicillin" in titles
    assert "Blood Pressure" in titles
    assert "Active Medication" in titles


def test_healthcare_recommendation_critical_override() -> None:
    req = RecommendationRequest(
        predicted_disease="Heart Attack",
        symptoms=["chest_pain", "cold_sweats"],
        risk_category="Critical",
    )
    res = generate_healthcare_recommendations(req)
    assert "CRITICAL EMERGENCY PRIORITY" in res.urgency_banner
    assert "Cardiologist" in res.recommended_specialist


def test_healthcare_recommendation_category_fallback() -> None:
    req = RecommendationRequest(
        predicted_disease="Unknown Rare Virus",
        disease_category="Hepatic",
        symptoms=["yellowing_of_eyes"],
        risk_category="Moderate",
    )
    res = generate_healthcare_recommendations(req)
    assert res.matched_profile == "Hepatic"
    assert "Hepatologist" in res.recommended_specialist


def test_api_healthcare_endpoints(client: TestClient) -> None:
    spec_res = client.get("/api/v1/recommendations/specialties")
    assert spec_res.status_code == 200
    assert spec_res.json()["total_conditions_covered"] >= 10

    hc_res = client.post(
        "/api/v1/recommendations/healthcare",
        json={
            "predicted_disease": "Dengue",
            "symptoms": ["high_fever", "joint_pain"],
            "risk_category": "High",
            "medical_history": {"allergies": ["Sulfa drugs"]},
        },
    )
    assert hc_res.status_code == 200
    data = hc_res.json()
    assert data["matched_profile"] == "Dengue"
    assert any("Sulfa drugs" in p["title"] for p in data["safety_precautions"])
