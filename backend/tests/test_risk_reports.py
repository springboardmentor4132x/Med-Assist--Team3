from fastapi.testclient import TestClient

from app.models import HealthRiskAssessment
from tests.report_helpers import login_headers, other_patient_headers


def test_risk_report_preserves_emergency_vitals_and_full_assessment(client: TestClient, db_session):
    headers = login_headers(client)
    assessed = client.post("/api/v1/risk/categorize", headers=headers, json={
        "symptoms": [{"symptom_id": "chest_pain", "severity": "severe", "duration_days": 1}],
        "vitals": {"spo2": 88, "heart_rate": 130},
    })
    assert assessed.status_code == 200
    risk = assessed.json()
    assert risk["emergency_assessment"]["is_emergency"] is True
    response = client.post("/api/v1/reports/risk-assessment", headers=headers, json={"risk_assessment_id": risk["assessment_id"]})
    assert response.status_code == 201
    report = response.json()
    assert report["data"]["assessment"] == risk
    assert report["data"]["snapshot_complete"] is True
    assert report["data"]["input_context"]["request_snapshot"]["vitals"]["spo2"] == 88
    assert "Emergency identified" in str(report["sections"])
    assert all(action in str(report["sections"]) for action in risk["emergency_assessment"]["immediate_actions"])
    source = db_session.get(HealthRiskAssessment, risk["assessment_id"])
    source.risk_score = 0
    source.input_context = {}
    db_session.commit()
    assert client.get("/api/v1/reports/" + report["id"], headers=headers).json() == report


def test_legacy_risk_report_explicitly_marks_missing_details(client: TestClient, db_session):
    headers = login_headers(client)
    source = HealthRiskAssessment(user_id=1, risk_score=0, status="provisional", contributing_factors=[], input_context={})
    db_session.add(source)
    db_session.commit()
    response = client.post("/api/v1/reports/risk-assessment", headers=headers, json={"risk_assessment_id": source.id})
    assert response.status_code == 201
    report = response.json()
    assert report["data"]["snapshot_complete"] is False
    assert report["data"]["recorded_category"] is None
    assert report["data"]["recorded_score"] == 0
    assert report["data"]["assessment"] is None
    assert "Legacy record" in str(report["sections"])
    assert "not been reconstructed" in str(report["sections"])
    assert "Emergency identified" not in str(report["sections"])


def test_risk_report_generation_and_retrieval_respect_patient_access(client: TestClient, db_session):
    owner = login_headers(client)
    other = other_patient_headers(client)
    source = HealthRiskAssessment(user_id=1, risk_score=75, status="categorized:high", input_context={}, contributing_factors=[])
    db_session.add(source)
    db_session.commit()
    body = {"risk_assessment_id": source.id}
    assert client.post("/api/v1/reports/risk-assessment", json=body).status_code == 401
    assert client.post("/api/v1/reports/risk-assessment", headers=other, json=body).status_code == 404
    doctor = login_headers(client, "doctor")
    report = client.post("/api/v1/reports/risk-assessment", headers=doctor, json=body)
    assert report.status_code == 201
    assert report.json()["patient_id"] == 1
    assert client.get("/api/v1/reports/" + report.json()["id"], headers=owner).status_code == 200
    assert client.get("/api/v1/reports/" + report.json()["id"], headers=other).status_code == 404
    assert client.post("/api/v1/reports/risk-assessment", headers=owner, json={"risk_assessment_id": 999999}).status_code == 404
    assert client.get("/api/v1/reports?report_type=risk_assessment", headers=owner).json()[0]["id"] == report.json()["id"]
