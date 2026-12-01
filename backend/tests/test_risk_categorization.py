"""Automated test suite for Module 4 (Component 4): Unified Risk Categorization."""

from fastapi.testclient import TestClient

from app.schemas.emergency import VitalSignsInput
from app.schemas.risk_categorization import RiskCategorizationRequest
from app.schemas.severity import SymptomSeverityInputItem
from app.services.risk_categorization_service import categorize_patient_risk


def test_categorize_low_risk_presentation() -> None:
    req = RiskCategorizationRequest(
        symptoms=[
            SymptomSeverityInputItem(symptom_id="fatigue", severity="mild", duration_days=1),
            SymptomSeverityInputItem(symptom_id="cough", severity="mild", duration_days=1),
        ],
        vitals=VitalSignsInput(heart_rate=72, systolic_bp=118, spo2=98.0, temperature=36.9),
        disease_prediction={"predicted_disease": "Common Cold", "urgency_level": "low"},
    )
    res = categorize_patient_risk(req, medical_history={})
    assert res.risk_category == "Low"
    assert res.composite_risk_score < 35.0
    assert res.escalation_triggered is False
    assert len(res.domain_breakdown) == 4


def test_categorize_moderate_risk_with_chronic_and_lifestyle() -> None:
    req = RiskCategorizationRequest(
        symptoms=[
            SymptomSeverityInputItem(symptom_id="high_fever", severity="moderate", duration_days=3),
            SymptomSeverityInputItem(symptom_id="headache", severity="moderate", duration_days=2),
        ],
        disease_prediction={"predicted_disease": "Typhoid", "urgency_level": "moderate"},
    )
    history = {
        "chronic_conditions": ["hypertension"],
        "family_history": ["diabetes"],
        "lifestyle_factors": {
            "smoking_status": "current",
            "physical_activity": "sedentary",
        },
    }
    res = categorize_patient_risk(req, medical_history=history)
    assert res.risk_category in ["Moderate", "High"]
    assert res.composite_risk_score >= 35.0
    assert res.health_risk_calculation["risk_score"] >= 30


def test_categorize_high_risk_severe_respiratory() -> None:
    req = RiskCategorizationRequest(
        symptoms=[
            SymptomSeverityInputItem(symptom_id="high_fever", severity="severe", duration_days=6),
            SymptomSeverityInputItem(symptom_id="breathlessness", severity="severe", duration_days=3),
            SymptomSeverityInputItem(symptom_id="cough", severity="severe", duration_days=6),
            SymptomSeverityInputItem(symptom_id="chest_pain", severity="moderate", duration_days=2),
        ],
        disease_prediction={"predicted_disease": "Pneumonia", "urgency_level": "high"},
    )
    res = categorize_patient_risk(req, medical_history={"chronic_conditions": ["asthma"]})
    assert res.risk_category in ["High", "Critical"]
    assert res.composite_risk_score >= 65.0


def test_categorize_critical_emergency_override() -> None:
    req = RiskCategorizationRequest(
        symptoms=[
            SymptomSeverityInputItem(symptom_id="chest_pain", severity="severe", duration_days=1),
            SymptomSeverityInputItem(symptom_id="radiating_arm_pain", severity="severe", duration_days=1),
            SymptomSeverityInputItem(symptom_id="cold_sweats", severity="moderate", duration_days=1),
        ],
        vitals=VitalSignsInput(heart_rate=118, systolic_bp=185, spo2=89.0),
    )
    res = categorize_patient_risk(req, medical_history={})
    assert res.risk_category == "Critical"
    assert res.composite_risk_score >= 85.0
    assert res.escalation_triggered is True
    assert res.emergency_assessment.is_emergency is True


def test_api_categorize_authenticated_persistence_and_rbac(client: TestClient) -> None:
    # 1. Guest call succeeds without persistence
    guest_res = client.post(
        "/api/v1/risk/categorize",
        json={"symptoms": ["fatigue", "cough"]},
    )
    assert guest_res.status_code == 200
    assert guest_res.json()["assessment_id"] is None

    # 2. Patient login & call persists assessment
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "patient@medassist.ai", "password": "Patient@123"},
    )
    assert login.status_code == 200
    patient_token = login.json()["access_token"]

    auth_res = client.post(
        "/api/v1/risk/categorize",
        headers={"Authorization": f"Bearer {patient_token}"},
        json={
            "symptoms": [
                {"symptom_id": "high_fever", "severity": "severe", "duration_days": 5},
                {"symptom_id": "chills", "severity": "moderate", "duration_days": 4},
            ],
            "vitals": {"temperature": 39.5, "heart_rate": 102},
            "disease_prediction": {"predicted_disease": "Malaria", "urgency_level": "high"},
        },
    )
    assert auth_res.status_code == 200
    data = auth_res.json()
    assert data["assessment_id"] is not None
    assert data["risk_category"] in ["Moderate", "High", "Critical"]

    # 3. Patient lists own history
    my_hist = client.get(
        "/api/v1/risk/assessments/me",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert my_hist.status_code == 200
    assert len(my_hist.json()) >= 1

    # 4. Patient cannot view arbitrary patient endpoint (RBAC 403)
    forbidden = client.get(
        "/api/v1/risk/assessments/patient/1",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert forbidden.status_code == 403

    # 5. Doctor login can query patient assessments
    doc_login = client.post(
        "/api/v1/auth/login",
        json={"email": "doctor@medassist.ai", "password": "Doctor@123"},
    )
    assert doc_login.status_code == 200
    doc_token = doc_login.json()["access_token"]
    patient_id = my_hist.json()[0]["user_id"]

    doc_view = client.get(
        f"/api/v1/risk/assessments/patient/{patient_id}",
        headers={"Authorization": f"Bearer {doc_token}"},
    )
    assert doc_view.status_code == 200
    assert len(doc_view.json()) >= 1


def test_api_categorize_empty_symptoms_422(client: TestClient) -> None:
    res = client.post("/api/v1/risk/categorize", json={"symptoms": []})
    assert res.status_code == 422
