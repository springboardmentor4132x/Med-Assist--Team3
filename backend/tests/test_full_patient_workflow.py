"""Acceptance flow spanning all seven modules in an isolated test database."""
from datetime import datetime, timedelta, timezone
from io import BytesIO

from pypdf import PdfReader

from tests.report_helpers import login_headers


def test_complete_patient_workflow_reports_analytics_permissions_and_logout(client):
    credentials = {"email": "qa-workflow@example.com", "password": "Workflow@123"}
    registered = client.post("/api/v1/auth/register", json={
        **credentials, "full_name": "QA workflow patient", "role": "patient",
    })
    assert registered.status_code == 201
    tokens = registered.json()
    headers = {"Authorization": "Bearer " + tokens["access_token"]}
    user = client.get("/api/v1/auth/me", headers=headers).json()
    patient_id = user["id"]
    profile = client.put("/api/v1/profile/me", headers=headers, json={"full_name": "QA updated patient"})
    assert profile.status_code == 200 and profile.json()["full_name"] == "QA updated patient"
    history = client.put("/api/v1/medical-history/me", headers=headers, json={
        "blood_group": "O+", "chronic_conditions": ["asthma"], "allergies": ["Penicillin"],
        "family_history": ["Diabetes"], "lifestyle_factors": {"smoking_status": "never"},
    })
    assert history.status_code == 200
    symptoms = [{"symptom_id": "cough", "severity": "moderate", "duration_days": 3},
                {"symptom_id": "high_fever", "severity": "mild", "duration_days": 2}]
    assessment = client.post("/api/v1/symptoms/submit", headers=headers, json={"symptoms": symptoms})
    assert assessment.status_code == 201
    assert assessment.json()["medical_history_context"]["allergies"] == ["Penicillin"]
    predicted = client.post("/api/v1/predictions/comprehensive", json={"symptoms": ["cough", "high_fever"]})
    assert predicted.status_code == 200
    prediction = predicted.json()
    assert prediction["model_information"]["clinical_validation"] is False
    risk = client.post("/api/v1/risk/categorize", headers=headers, json={
        "symptoms": symptoms, "vitals": {"spo2": 98, "heart_rate": 78, "temperature": 37},
        "disease_prediction": prediction["classification"],
    })
    assert risk.status_code == 200 and risk.json()["assessment_id"] is not None
    plan = client.post("/api/v1/recommendations/comprehensive", headers=headers, json={
        "predicted_disease": prediction["classification"]["predicted_disease"],
        "disease_category": prediction["classification"]["category"],
        "symptoms": ["cough", "high_fever"], "risk_category": risk.json()["risk_category"],
    })
    assert plan.status_code == 200 and plan.json()["plan_id"] is not None
    inputs = [("disease-prediction", {"symptom_assessment_id": assessment.json()["assessment_id"]}),
              ("risk-assessment", {"risk_assessment_id": risk.json()["assessment_id"]}), ("patient-summary", {})]
    reports = []
    for kind, payload in inputs:
        generated = client.post("/api/v1/reports/" + kind, headers=headers, json=payload)
        assert generated.status_code == 201
        report = generated.json()
        reports.append(report)
        assert report["patient_id"] == patient_id
        assert report["patient"]["full_name"] == "QA updated patient"
        assert client.get("/api/v1/reports/" + report["id"], headers=headers).json() == report
        for format in ("pdf", "html", "json"):
            exported = client.get(f"/api/v1/reports/{report['id']}/download?format={format}", headers=headers)
            assert exported.status_code == 200
            assert exported.headers["cache-control"] == "private, no-store"
            if format == "pdf":
                assert exported.content.startswith(b"%PDF")
                assert "QA updated patient" in PdfReader(BytesIO(exported.content)).pages[0].extract_text()
            elif format == "json":
                assert exported.json()["id"] == report["id"]
            else:
                assert "QA updated patient" in exported.text
    assert len(client.get("/api/v1/reports", headers=headers).json()) == 3
    today = datetime.now(timezone.utc).date()
    params = {"start_date": str(today - timedelta(days=1)), "end_date": str(today + timedelta(days=1))}
    disease = client.get("/api/v1/analytics/disease-predictions", headers=headers, params=params)
    assert disease.status_code == 200 and disease.json()["distinct_checks"] == 1
    trends = client.get("/api/v1/analytics/symptom-trends", headers=headers, params=params)
    assert trends.status_code == 200 and trends.json()["valid_checks"] == 1
    insights = client.get("/api/v1/analytics/healthcare-insights", headers=headers, params=params)
    assert insights.status_code == 200 and insights.json()["care_plans"] == 1
    assert client.get("/api/v1/analytics/system-performance", headers=headers).status_code == 403
    assert client.get("/api/v1/analytics/disease-predictions?scope=platform", headers=headers).status_code == 403
    doctor = login_headers(client, "doctor")
    assert client.get(f"/api/v1/medical-history/patient/{patient_id}", headers=doctor).status_code == 404
    shared = client.put("/api/v1/access/grants", headers=headers, json={"provider_email": "doctor@medassist.ai"})
    assert shared.status_code == 200
    assert client.get(f"/api/v1/medical-history/patient/{patient_id}", headers=doctor).status_code == 200
    assert client.get("/api/v1/analytics/symptom-trends", headers=doctor, params={**params, "patient_id": patient_id}).status_code == 200
    other = login_headers(client)
    assert client.get("/api/v1/reports/" + reports[0]["id"], headers=other).status_code == 404
    admin = login_headers(client, "admin")
    assert client.get("/api/v1/analytics/system-performance", headers=admin).status_code == 200
    assert client.get("/api/v1/analytics/disease-predictions?scope=platform", headers=admin).status_code == 200
    signed_out = client.post("/api/v1/auth/logout", headers=headers, json={"refresh_token": tokens["refresh_token"]})
    assert signed_out.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    assert client.post("/api/v1/auth/login", json=credentials).status_code == 200
