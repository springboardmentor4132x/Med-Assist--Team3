"""Automated tests for Module 5 (Component 2: Preventive Care Suggestions)."""

from fastapi.testclient import TestClient

from app.schemas.recommendations import RecommendationRequest
from app.services.preventive_care_service import (
    generate_preventive_care_suggestions,
)


def test_preventive_care_infectious_vector_and_hygiene() -> None:
    req = RecommendationRequest(
        predicted_disease="Malaria",
        symptoms=["high_fever", "chills"],
        risk_category="High",
    )
    res = generate_preventive_care_suggestions(req)
    assert res.matched_profile == "Malaria"
    assert any("mosquito" in m.lower() for m in res.preventive_measures)
    assert any("wash hands" in h.lower() for h in res.contagion_and_hygiene_precautions)
    assert len(res.recommended_screenings) >= 2


def test_preventive_care_family_history_and_age_prompts() -> None:
    req = RecommendationRequest(
        predicted_disease="Hypertension",
        patient_age=65,
        medical_history={"family_history": ["Diabetes", "Heart Disease"]},
    )
    res = generate_preventive_care_suggestions(req)
    screenings_text = " ".join(res.recommended_screenings).lower()
    vacc_text = " ".join(res.vaccination_reminders).lower()
    assert "hba1c" in screenings_text
    assert "lipid" in screenings_text
    assert "age 60+" in vacc_text


def test_api_preventive_care_endpoint(client: TestClient) -> None:
    res = client.post(
        "/api/v1/recommendations/preventive-care",
        json={
            "predicted_disease": "Bronchial Asthma",
            "symptoms": ["cough", "breathlessness"],
            "risk_category": "High",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["matched_profile"] == "Bronchial Asthma"
    assert len(data["vaccination_reminders"]) >= 1
    assert len(data["recommended_screenings"]) >= 1
