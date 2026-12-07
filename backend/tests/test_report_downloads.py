from io import BytesIO
from uuid import uuid4

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.models import HealthReport, User
from tests.report_helpers import login_headers, other_patient_headers, symptom_source


def summary_report(client, headers):
    response = client.post("/api/v1/reports/patient-summary", headers=headers, json={})
    assert response.status_code == 201
    return response.json()


def test_download_formats_preserve_report_and_escape_untrusted_text(client: TestClient, db_session):
    headers = login_headers(client)
    patient = db_session.get(User, 1)
    patient.full_name = 'Zoë <script>alert("x")</script> & Co.'
    db_session.commit()
    report = summary_report(client, headers)
    path = "/api/v1/reports/" + report["id"] + "/download"
    pdf = client.get(path + "?format=pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF-")
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["cache-control"] == "private, no-store"
    assert pdf.headers["x-content-type-options"] == "nosniff"
    assert pdf.headers["content-disposition"] == f'attachment; filename="medassist-{report["id"]}.pdf"'
    text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf.content)).pages)
    assert patient.full_name in text
    assert report["title"] in text
    assert report["id"] in text
    assert "Educational guidance" in text
    assert "Page 1" in text
    html = client.get(path + "?format=html", headers=headers)
    assert html.status_code == 200
    assert "&lt;script&gt;" in html.text
    assert "<script>" not in html.text
    assert "sandbox" in html.headers["content-security-policy"]
    downloaded = client.get(path + "?format=json", headers=headers)
    assert downloaded.status_code == 200
    assert downloaded.json() == report


def test_all_download_formats_enforce_patient_access(client: TestClient):
    owner = login_headers(client)
    other = other_patient_headers(client)
    report = summary_report(client, owner)
    for format in ("pdf", "html", "json"):
        path = f"/api/v1/reports/{report['id']}/download?format={format}"
        assert client.get(path).status_code == 401
        assert client.get(path, headers=other).status_code == 404
    doctor = login_headers(client, "doctor")
    assert client.get(f"/api/v1/reports/{report['id']}/download?format=pdf", headers=doctor).status_code == 200
    assert client.get(f"/api/v1/reports/{report['id']}/download?format=invalid", headers=owner).status_code == 422
    assert client.get(f"/api/v1/reports/{uuid4()}/download", headers=owner).status_code == 404


def test_pdf_long_content_spans_pages_without_losing_text(client: TestClient, db_session):
    headers = login_headers(client)
    report = summary_report(client, headers)
    record = db_session.get(HealthReport, report["id"])
    record.payload = {**record.payload, "sections": [{"title": "Long history", "fields": [{"label": "Details", "value": ("A long recorded history entry with several words. " * 180) + "FINAL-CONTENT-MARKER"}, {"label": "Unbroken record", "value": "LongWord" * 400}]}]}
    db_session.commit()
    response = client.get(f"/api/v1/reports/{report['id']}/download", headers=headers)
    assert response.status_code == 200
    reader = PdfReader(BytesIO(response.content))
    assert len(reader.pages) > 1
    text = "\n".join(page.extract_text() for page in reader.pages)
    assert "FINAL-CONTENT-MARKER" in text
    assert "LongWord" in text
    assert all(f"Page {index + 1}" in page.extract_text() for index, page in enumerate(reader.pages))
    assert all(report["id"] in page.extract_text() for page in reader.pages)


def test_unsupported_pdf_characters_remain_available_in_unicode_downloads(client: TestClient, db_session):
    headers = login_headers(client)
    patient = db_session.get(User, 1)
    patient.full_name = "शिवा"
    db_session.commit()
    report = summary_report(client, headers)
    path = f"/api/v1/reports/{report['id']}/download"
    response = client.get(path + "?format=pdf", headers=headers)
    assert response.status_code == 422
    assert "HTML or JSON" in response.json()["detail"]
    assert "शिवा" in client.get(path + "?format=html", headers=headers).text
    assert client.get(path + "?format=json", headers=headers).json()["patient"]["full_name"] == "शिवा"


def test_disease_and_risk_reports_are_downloadable(client: TestClient):
    headers = login_headers(client)
    source = symptom_source(client, headers)
    disease = client.post("/api/v1/reports/disease-prediction", headers=headers, json={"symptom_assessment_id": source["assessment_id"]})
    assert disease.status_code == 201
    risk = client.post("/api/v1/risk/categorize", headers=headers, json={"symptoms": ["chest_pain"], "vitals": {"spo2": 88}})
    assert risk.status_code == 200
    risk_report = client.post("/api/v1/reports/risk-assessment", headers=headers, json={"risk_assessment_id": risk.json()["assessment_id"]})
    assert risk_report.status_code == 201
    for report in (disease.json(), risk_report.json()):
        response = client.get(f"/api/v1/reports/{report['id']}/download", headers=headers)
        assert response.status_code == 200
        text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        assert report["title"] in text
        if report["report_type"] == "risk_assessment":
            assert "Emergency identified" in text
