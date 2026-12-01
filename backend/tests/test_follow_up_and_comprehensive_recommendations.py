"""Automated tests for Module 5 (Component 4: Follow-Up Guidance & Comprehensive Plan)."""

from fastapi.testclient import TestClient

from app.schemas.recommendations import RecommendationRequest
from app.services.follow_up_service import (
    generate_comprehensive_recommendations,
    generate_follow_up_guidance,
)


def test_follow_up_timelines_by_risk_tier() -> None:
    crit = generate_follow_up_guidance(
        RecommendationRequest(predicted_disease="Heart Attack", risk_category="Critical")
    )
    assert crit.urgency_level == "CRITICAL_EMERGENCY"
    assert "Immediate" in crit.follow_up_window

    high = generate_follow_up_guidance(
        RecommendationRequest(predicted_disease="Pneumonia", risk_category="High")
    )
    assert high.urgency_level == "HIGH_URGENCY"
    assert "Same Day" in high.follow_up_window

    mod = generate_follow_up_guidance(
        RecommendationRequest(predicted_disease="Diabetes", risk_category="Moderate")
    )
    assert mod.urgency_level == "MODERATE_PRIORITY"
    assert "24–48 Hours" in mod.follow_up_window

    low = generate_follow_up_guidance(
        RecommendationRequest(predicted_disease="GERD", risk_category="Low")
    )
    assert low.urgency_level == "ROUTINE_MONITORING"
    assert len(low.questions_for_doctor) >= 3


def test_comprehensive_recommendation_service() -> None:
    req = RecommendationRequest(
        predicted_disease="Diabetes",
        symptoms=["polyuria", "fatigue"],
        risk_category="Moderate",
        medical_history={
            "allergies": ["Sulfa"],
            "lifestyle_factors": {"smoking_status": "current", "physical_activity": "sedentary"},
        },
    )
    res = generate_comprehensive_recommendations(req)
    assert res.condition_context == "Diabetes"
    assert "Endocrinologist" in res.healthcare.recommended_specialist
    assert any("Sulfa" in p.title for p in res.healthcare.safety_precautions)
    assert any("hba1c" in s.lower() for s in res.preventive_care.recommended_screenings)
    assert len(res.lifestyle_advice.personalized_habit_adjustments) >= 3
    assert "24–48 Hours" in res.follow_up.follow_up_window


def test_api_follow_up_comprehensive_and_rbac_history(client: TestClient) -> None:
    # 1. Guest follow-up endpoint
    fu = client.post(
        "/api/v1/recommendations/follow-up",
        json={"predicted_disease": "Migraine", "risk_category": "Moderate"},
    )
    assert fu.status_code == 200
    assert fu.json()["urgency_level"] == "MODERATE_PRIORITY"

    # 2. Guest comprehensive endpoint (plan_id is None)
    guest_comp = client.post(
        "/api/v1/recommendations/comprehensive",
        json={
            "predicted_disease": "COVID-19",
            "symptoms": ["fever", "cough"],
            "risk_category": "High",
        },
    )
    assert guest_comp.status_code == 200
    assert guest_comp.json()["plan_id"] is None

    # 3. Authenticated patient persists plan & reads /plans/me
    p_login = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@medassist.ai", "password": "Patient@123"},
    )
    assert p_login.status_code == 200
    p_token = p_login.json()["access_token"]

    auth_comp = client.post(
        "/api/v1/recommendations/comprehensive",
        headers={"Authorization": f"Bearer {p_token}"},
        json={
            "predicted_disease": "Bronchial Asthma",
            "symptoms": ["cough", "breathlessness"],
            "risk_category": "High",
        },
    )
    assert auth_comp.status_code == 200
    assert auth_comp.json()["plan_id"] is not None

    my_plans = client.get(
        "/api/v1/recommendations/plans/me",
        headers={"Authorization": f"Bearer {p_token}"},
    )
    assert my_plans.status_code == 200
    assert len(my_plans.json()) >= 1
    patient_id = my_plans.json()[0]["user_id"]

    # 4. Patient blocked from arbitrary patient RBAC route
    forbidden = client.get(
        f"/api/v1/recommendations/plans/patient/{patient_id}",
        headers={"Authorization": f"Bearer {p_token}"},
    )
    assert forbidden.status_code == 403

    # 5. Doctor allowed to inspect patient recommendation plans
    d_login = client.post(
        "/api/v1/auth/login",
        json={"email": "doctor@medassist.ai", "password": "Doctor@123"},
    )
    assert d_login.status_code == 200
    d_token = d_login.json()["access_token"]

    doc_view = client.get(
        f"/api/v1/recommendations/plans/patient/{patient_id}",
        headers={"Authorization": f"Bearer {d_token}"},
    )
    assert doc_view.status_code == 200
    assert len(doc_view.json()) >= 1
