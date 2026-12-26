from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
from pypdf import PdfReader

from app.models import HealthReport, HealthRiskAssessment, SymptomSubmission
from tests.report_helpers import login_headers, other_patient_headers, symptom_source


@pytest.mark.parametrize("kind,model", [("symptom_assessment", SymptomSubmission), ("risk_assessment", HealthRiskAssessment)])
def test_report_source_pagination_permissions_and_utc(client, db_session, kind, model):
    owner = login_headers(client)
    for index in range(23):
        values = {"user_id": 1, "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=index)}
        if kind == "symptom_assessment":
            values["symptoms"] = [{"symptom_id": "cough", "name": f"Cough {index}"}]
        else:
            values.update(risk_score=0, status="provisional", input_context={})
        db_session.add(model(**values))
    db_session.commit()
    path = f"/api/v1/reports/sources?kind={kind}&patient_id=1&limit=20"
    first = client.get(path, headers=owner)
    second = client.get(path + "&offset=20", headers=owner)
    assert first.status_code == second.status_code == 200
    assert len(first.json()) == 20
    assert len(second.json()) == 3
    assert len({item["id"] for item in first.json() + second.json()}) == 23
    assert all(item["recorded_at"].endswith("Z") for item in first.json())
    assert first.headers["cache-control"] == "private, no-store"
    if kind == "risk_assessment":
        assert all(item["label"] == "Partial risk record" for item in first.json())
    other = other_patient_headers(client)
    assert client.get(path).status_code == 401
    assert client.get(path, headers=other).status_code == 404
    doctor = login_headers(client, "doctor")
    assert client.get(path, headers=doctor).status_code == 200
    assert client.get(path + "&offset=-1", headers=owner).status_code == 422
    assert client.get("/api/v1/reports/sources?kind=invalid", headers=owner).status_code == 422


def test_reports_show_original_decimal_score_not_rounded_storage_score(client, db_session):
    headers = login_headers(client)
    assessed = client.post("/api/v1/risk/categorize", headers=headers, json={"symptoms": ["cough"]})
    assert assessed.status_code == 200
    source = db_session.get(HealthRiskAssessment, assessed.json()["assessment_id"])
    context = deepcopy(source.input_context)
    context["assessment_snapshot"]["composite_risk_score"] = 14.75
    source.input_context = context
    source.risk_score = 15
    db_session.commit()
    response = client.post("/api/v1/reports/risk-assessment", headers=headers, json={"risk_assessment_id": source.id})
    assert response.status_code == 201
    fields = response.json()["sections"][0]["fields"]
    assert {item["label"]: item["value"] for item in fields}["Composite risk score"] == "14.75/100"
    assert response.json()["data"]["recorded_score"] == 15


def test_saved_urgent_steps_appear_in_priority_and_on_first_summary_pdf_page(client):
    headers = login_headers(client)
    assessed = client.post("/api/v1/risk/categorize", headers=headers, json={"symptoms": ["cough"], "vitals": {"spo2": 88}})
    assert assessed.status_code == 200
    risk = assessed.json()
    assert risk["emergency_assessment"]["is_emergency"] is True
    steps = risk["emergency_assessment"]["immediate_actions"] or risk["preventive_next_steps"]
    assert steps
    response = client.post("/api/v1/reports/risk-assessment", headers=headers, json={"risk_assessment_id": risk["assessment_id"]})
    assert response.status_code == 201
    priority = {item["label"]: item["value"] for item in response.json()["sections"][0]["fields"]}
    assert priority["Recorded urgent next steps"] == "\n".join(steps)
    summary = client.post("/api/v1/reports/patient-summary", headers=headers, json={})
    assert summary.status_code == 201
    pdf = client.get(f"/api/v1/reports/{summary.json()['id']}/download", headers=headers)
    assert pdf.status_code == 200
    first_page = PdfReader(BytesIO(pdf.content)).pages[0].extract_text()
    assert "Critical" in first_page
    assert steps[0] in first_page


def test_incomplete_saved_data_returns_actionable_errors_without_creating_reports(client, db_session):
    headers = login_headers(client)
    check = symptom_source(client, headers)
    source = db_session.get(SymptomSubmission, check["assessment_id"])
    original = deepcopy(source.symptoms)
    source.symptoms = [{"symptom_id": "cough"}]
    db_session.commit()
    failed = client.post("/api/v1/reports/disease-prediction", headers=headers, json={"symptom_assessment_id": source.id})
    assert failed.status_code == 409
    incomplete_summary = client.post("/api/v1/reports/patient-summary", headers=headers, json={})
    assert incomplete_summary.status_code == 409
    assert "saved symptom check is incomplete" in incomplete_summary.json()["detail"].lower()
    assert db_session.query(HealthReport).count() == 0
    source.symptoms = original
    db_session.commit()
    report = client.post("/api/v1/reports/disease-prediction", headers=headers, json={"symptom_assessment_id": source.id})
    assert report.status_code == 201
    stored = db_session.get(HealthReport, report.json()["id"])
    stored.payload = {**stored.payload, "data": {}}
    db_session.commit()
    summary = client.post("/api/v1/reports/patient-summary", headers=headers, json={})
    assert summary.status_code == 409
    assert "latest saved disease prediction is incomplete" in summary.json()["detail"].lower()
    stored.payload = {}
    db_session.commit()
    assert client.get(f"/api/v1/reports/{stored.id}", headers=headers).status_code == 409
    assert client.get(f"/api/v1/reports/{stored.id}/download", headers=headers).status_code == 409


def test_malformed_nested_risk_records_return_409_without_saving_reports(client, db_session):
    headers = login_headers(client)
    cases = [({"request_snapshot": None}, []), ({"request_snapshot": []}, []),
             ({"request_snapshot": "invalid"}, []), ({"request_snapshot": {"vitals": ["invalid"]}}, []),
             ({"request_snapshot": {"vitals": {"spo2": "invalid"}}}, []),
             ({}, ["invalid"]), ({}, {"factor": "invalid container"}), ([], [])]
    for context, factors in cases:
        source = HealthRiskAssessment(user_id=1, status="provisional", risk_score=0,
                                      input_context=context, contributing_factors=factors)
        db_session.add(source)
        db_session.commit()
        response = client.post("/api/v1/reports/risk-assessment", headers=headers, json={"risk_assessment_id": source.id})
        assert response.status_code == 409
        assert "new risk assessment" in response.json()["detail"].lower()
        assert client.post("/api/v1/reports/patient-summary", headers=headers, json={}).status_code == 409
        assert db_session.query(HealthReport).count() == 0
        db_session.delete(source)
        db_session.commit()
    legacy = HealthRiskAssessment(user_id=1, status="provisional", risk_score=0, input_context={}, contributing_factors=[])
    db_session.add(legacy)
    db_session.commit()
    assert client.post("/api/v1/reports/risk-assessment", headers=headers, json={"risk_assessment_id": legacy.id}).status_code == 201
