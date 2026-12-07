from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.models import MedicalHistory
from tests.report_helpers import login_headers, other_patient_headers, symptom_source


def test_summary_combines_dated_records_and_freezes_history(client: TestClient):
    headers = login_headers(client)
    assert client.put("/api/v1/medical-history/me", headers=headers, json={"allergies": ["Penicillin"], "chronic_conditions": ["asthma"], "current_medications": [{"name": "Recorded medicine", "dosage": "10 mg", "frequency": "Daily"}]}).status_code == 200
    check = symptom_source(client, headers)
    disease = client.post("/api/v1/reports/disease-prediction", headers=headers, json={"symptom_assessment_id": check["assessment_id"]})
    assert disease.status_code == 201
    risk = client.post("/api/v1/risk/categorize", headers=headers, json={"symptoms": ["chest_pain"], "vitals": {"spo2": 88}})
    assert risk.status_code == 200
    plan = client.post("/api/v1/recommendations/comprehensive", headers=headers, json={"predicted_disease": "Common Cold", "symptoms": ["cough"], "risk_category": "Critical"})
    assert plan.status_code == 200
    response = client.post("/api/v1/reports/patient-summary", headers=headers, json={})
    assert response.status_code == 201
    summary = response.json()
    data = summary["data"]
    assert data["medical_history"]["allergies"] == ["Penicillin"]
    assert data["record_counts"] == {"symptom_checks": 1, "risk_assessments": 1, "care_plans": 1}
    assert data["latest_disease_report"]["report_id"] == disease.json()["id"]
    assert data["latest_risk_assessment"]["assessment"]["assessment_id"] == risk.json()["assessment_id"]
    assert data["latest_care_plan"] == plan.json()
    assert {source["kind"] for source in summary["sources"]} == {"medical_history", "symptom_assessment", "disease_prediction_report", "risk_assessment", "recommendation_plan"}
    assert all(source["recorded_at"].endswith("Z") or source["recorded_at"].endswith("+00:00") for source in summary["sources"])
    assert "different checks" in str(summary["sections"])
    assert "Emergency identified" in str(summary["sections"])
    assert summary["sections"][1]["title"] == "Latest recorded care priority"
    assert "Critical" in str(summary["sections"][1]["fields"])
    assert "Recorded medicine" in str(summary["sections"])
    assert client.put("/api/v1/medical-history/me", headers=headers, json={"allergies": []}).status_code == 200
    assert client.get("/api/v1/reports/" + summary["id"], headers=headers).json() == summary


def test_empty_patient_summary_marks_unknowns_and_does_not_create_history(client: TestClient, db_session):
    headers = login_headers(client)
    assert db_session.scalar(select(func.count()).select_from(MedicalHistory)) == 0
    response = client.post("/api/v1/reports/patient-summary", headers=headers, json={})
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["medical_history"] is None
    assert data["latest_disease_report"] is None
    assert data["latest_risk_assessment"] is None
    assert data["latest_care_plan"] is None
    assert set(data["record_counts"].values()) == {0}
    assert response.json()["sources"] == []
    assert "Not recorded" in str(response.json()["sections"])
    assert "Low" not in str(response.json()["sections"])
    assert db_session.scalar(select(func.count()).select_from(MedicalHistory)) == 0


def test_summary_requires_own_patient_or_authorized_provider(client: TestClient):
    owner = login_headers(client)
    other = other_patient_headers(client)
    assert client.post("/api/v1/reports/patient-summary", json={}).status_code == 401
    assert client.post("/api/v1/reports/patient-summary", headers=other, json={"patient_id": 1}).status_code == 404
    assert client.post("/api/v1/reports/patient-summary", headers=owner, json={"patient_id": 999999}).status_code == 404
    doctor = login_headers(client, "doctor")
    report = client.post("/api/v1/reports/patient-summary", headers=doctor, json={"patient_id": 1})
    assert report.status_code == 201
    assert client.get("/api/v1/reports/" + report.json()["id"], headers=owner).status_code == 200
    assert client.get("/api/v1/reports/" + report.json()["id"], headers=other).status_code == 404
