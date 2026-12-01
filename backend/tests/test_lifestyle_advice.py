"""Automated tests for Module 5 (Component 3: Lifestyle Advice)."""

from fastapi.testclient import TestClient

from app.schemas.recommendations import RecommendationRequest
from app.services.lifestyle_service import generate_lifestyle_advice


def test_lifestyle_advice_personalized_for_smoker_sedentary_short_sleep() -> None:
    req = RecommendationRequest(
        predicted_disease="Hypertension",
        risk_category="Moderate",
        medical_history={
            "lifestyle_factors": {
                "smoking_status": "current",
                "alcohol_consumption": "heavy",
                "physical_activity": "sedentary",
                "sleep_hours": 5.0,
            }
        },
    )
    res = generate_lifestyle_advice(req)
    assert res.matched_profile == "Hypertension"
    pillars = [p.pillar for p in res.personalized_habit_adjustments]
    assert "Habit Modification" in pillars
    assert "Physical Activity & Rest" in pillars
    assert "Sleep Hygiene" in pillars
    assert "Nutrition & Hydration" in pillars
    avoid_str = " ".join(res.things_to_avoid).lower()
    assert "cigarettes" in avoid_str or "sodium" in avoid_str


def test_lifestyle_advice_acute_high_risk_prioritizes_rest() -> None:
    req = RecommendationRequest(
        predicted_disease="Pneumonia",
        risk_category="High",
    )
    res = generate_lifestyle_advice(req)
    assert "Acute Recovery Priority" in res.activity_and_rest[0]


def test_api_lifestyle_endpoint(client: TestClient) -> None:
    res = client.post(
        "/api/v1/recommendations/lifestyle",
        json={
            "predicted_disease": "GERD",
            "risk_category": "Low",
            "medical_history": {"lifestyle_factors": {"smoking_status": "never"}},
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["matched_profile"] == "GERD"
    assert len(data["nutrition_and_hydration"]) >= 1
    assert len(data["things_to_avoid"]) >= 1
