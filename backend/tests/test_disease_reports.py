from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.models import HealthReport, SymptomSubmission
from app.services import report_service
from app.services.disease_ml_service import PredictionModelUnavailable
from tests.report_helpers import login_headers, other_patient_headers, symptom_source


def test_disease_report_snapshot_round_trip(client: TestClient, db_session, monkeypatch):
    headers = login_headers(client)
    source = symptom_source(client, headers)
    response = client.post("/api/v1/reports/disease-prediction", headers=headers, json={"symptom_assessment_id": source["assessment_id"]})
    assert response.status_code == 201
    report = response.json()
    assert report["clinical_validation"] is False
    assert report["data"]["prediction"]["model_information"]["clinical_validation"] is False
    assert report["sources"][0]["id"] == source["assessment_id"]
    assert "report creation" in report["sources"][0]["note"]
    assert "not the probability" in report["clinical_disclaimer"]
    assert response.headers["cache-control"] == "private, no-store"
    # Later source edits and model outages must not silently change an existing report.
    stored = db_session.get(SymptomSubmission, source["assessment_id"])
    stored.symptoms = []
    db_session.commit()
    monkeypatch.setattr(report_service, "predict_comprehensive_assessment", lambda _: pytest.fail("Retrieval must not rerun the model"))
    retrieved = client.get("/api/v1/reports/" + report["id"], headers=headers)
    assert retrieved.status_code == 200
    assert retrieved.json() == report
    listing = client.get("/api/v1/reports?report_type=disease_prediction", headers=headers)
    assert [row["id"] for row in listing.json()] == [report["id"]]
    assert client.get("/api/v1/reports?offset=1&limit=1", headers=headers).json() == []
    assert db_session.scalar(select(func.count()).select_from(HealthReport)) == 1


def test_report_sources_and_reports_are_protected(client: TestClient):
    owner = login_headers(client)
    other = other_patient_headers(client)
    source = symptom_source(client, owner)
    body = {"symptom_assessment_id": source["assessment_id"]}
    assert client.post("/api/v1/reports/disease-prediction", json=body).status_code == 401
    assert client.post("/api/v1/reports/disease-prediction", headers=other, json=body).status_code == 404
    report = client.post("/api/v1/reports/disease-prediction", headers=owner, json=body).json()
    path = "/api/v1/reports/" + report["id"]
    assert client.get(path).status_code == 401
    assert client.get(path, headers=other).status_code == 404
    assert client.get("/api/v1/reports?patient_id=" + str(source["user_id"]), headers=other).status_code == 404
    assert client.get("/api/v1/reports", headers=other).json() == []
    doctor = login_headers(client, "doctor")
    assert client.get(path, headers=doctor).status_code == 200
    assert client.get("/api/v1/reports?patient_id=" + str(source["user_id"]), headers=doctor).json()[0]["id"] == report["id"]


def test_unavailable_prediction_does_not_create_a_report(client: TestClient, db_session, monkeypatch):
    headers = login_headers(client)
    source = symptom_source(client, headers)
    def unavailable(_):
        raise PredictionModelUnavailable("Model unavailable for report generation")
    monkeypatch.setattr(report_service, "predict_comprehensive_assessment", unavailable)
    response = client.post("/api/v1/reports/disease-prediction", headers=headers, json={"symptom_assessment_id": source["assessment_id"]})
    assert response.status_code == 503
    assert db_session.scalar(select(func.count()).select_from(HealthReport)) == 0


def test_report_input_validation_and_missing_records(client: TestClient):
    headers = login_headers(client)
    for body in ({}, {"symptom_assessment_id": 0}, {"symptom_assessment_id": True}, {"symptom_assessment_id": 1, "prediction": {"diagnosis": "forged"}}):
        assert client.post("/api/v1/reports/disease-prediction", headers=headers, json=body).status_code == 422
    assert client.post("/api/v1/reports/disease-prediction", headers=headers, json={"symptom_assessment_id": 999999}).status_code == 404
    assert client.get("/api/v1/reports/" + str(uuid4()), headers=headers).status_code == 404
    assert client.get("/api/v1/reports?limit=101", headers=headers).status_code == 422
    assert client.get("/api/v1/reports?report_type=forged", headers=headers).status_code == 422
