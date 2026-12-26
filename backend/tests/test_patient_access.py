"""Provider signup never grants access: approval and patient permission are separate."""

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from app.db.init_db import init_db, seed_demo_users
from app.db.session import Base
from app.manage_admin import create_administrator
from app.models import (
    AuthAuditLog,
    HealthReport,
    HealthRiskAssessment,
    PatientAccessGrant,
    ProviderApproval,
    RecommendationPlan,
    SymptomSubmission,
    User,
)
from app.services.patient_access_service import authorize_patient
from tests.report_helpers import login_headers, other_patient_headers, symptom_source


def record_paths(patient_id, report_id):
    return [
        f"/api/v1/medical-history/patient/{patient_id}",
        f"/api/v1/symptoms/assessments/patient/{patient_id}",
        f"/api/v1/risk/assessments/patient/{patient_id}",
        f"/api/v1/recommendations/plans/patient/{patient_id}",
        f"/api/v1/reports?patient_id={patient_id}",
        f"/api/v1/reports/sources?kind=symptom_assessment&patient_id={patient_id}",
        f"/api/v1/reports/sources?kind=risk_assessment&patient_id={patient_id}",
        f"/api/v1/reports/{report_id}",
        *[
            f"/api/v1/reports/{report_id}/download?format={fmt}"
            for fmt in ("pdf", "html", "json")
        ],
        *[
            f"/api/v1/analytics/{kind}?patient_id={patient_id}"
            for kind in ("disease-predictions", "symptom-trends", "healthcare-insights")
        ],
    ]


def check_records(client, headers, paths, expected):
    for path in paths:
        assert client.get(path, headers=headers).status_code == expected, path


@pytest.mark.parametrize("role", ["doctor", "clinic"])
def test_approval_consent_and_revocation_protect_every_patient_surface(
    client, db_session, role
):
    owner = login_headers(client)
    admin = login_headers(client, "admin")
    created = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Synthetic new provider",
            "email": f"new-{role}@example.com",
            "password": "AccessReview@123",
            "role": role,
            "provider_approved": True,
        },
    )
    assert created.status_code == 201
    provider_id = created.json()["user"]["id"]
    provider = {"Authorization": "Bearer " + created.json()["access_token"]}
    assert (
        client.get("/api/v1/access/status", headers=provider).json()[
            "provider_approved"
        ]
        is False
    )
    saved = client.post(
        "/api/v1/reports/patient-summary", headers=owner, json={}
    ).json()
    paths = record_paths(1, saved["id"])
    check_records(client, provider, paths, 403)
    assert client.get("/api/v1/access/patients", headers=provider).status_code == 403
    assert (
        client.put(
            f"/api/v1/access/providers/{provider_id}",
            headers=provider,
            json={"approved": True},
        ).status_code
        == 403
    )
    assert (
        client.put(
            "/api/v1/access/grants",
            headers=owner,
            json={"provider_email": f"new-{role}@example.com"},
        ).status_code
        == 404
    )

    approval_path = f"/api/v1/access/providers/{provider_id}"
    assert (
        client.put(approval_path, headers=admin, json={"approved": True}).status_code
        == 200
    )
    check_records(client, provider, paths, 404)
    assert client.get("/api/v1/access/patients", headers=provider).json() == []

    def grant():
        response = client.put(
            "/api/v1/access/grants",
            headers=owner,
            json={
                "provider_email": f"NEW-{role.upper()}@EXAMPLE.COM",
                "patient_id": 99999,
            },
        )
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"

    grant()
    grant()  # Repeated consent is idempotent; no duplicate permissions.
    assert db_session.scalar(
        select(PatientAccessGrant).where(
            PatientAccessGrant.patient_id == 1,
            PatientAccessGrant.provider_id == provider_id,
        )
    ).active
    check_records(client, provider, paths, 200)
    assert client.get("/api/v1/access/patients", headers=provider).json() == [
        {"id": 1, "full_name": "Aarav Sharma"}
    ]
    other = other_patient_headers(client)
    other_id = client.get("/api/v1/auth/me", headers=other).json()["id"]
    assert (
        client.get(
            f"/api/v1/medical-history/patient/{other_id}", headers=provider
        ).status_code
        == 404
    )
    original_report = client.get(f"/api/v1/reports/{saved['id']}", headers=owner).json()

    revoke_path = f"/api/v1/access/grants/{provider_id}"
    # A different patient's revoke request cannot change this patient's permission.
    assert client.delete(revoke_path, headers=other).status_code == 204
    assert client.get(paths[0], headers=provider).status_code == 200
    assert client.delete(revoke_path, headers=owner).status_code == 204
    check_records(client, provider, paths, 404)
    assert (
        client.get(f"/api/v1/reports/{saved['id']}", headers=owner).json()
        == original_report
    )
    grant()
    assert (
        client.put(approval_path, headers=admin, json={"approved": False}).status_code
        == 200
    )
    check_records(client, provider, paths, 403)
    assert (
        client.put(approval_path, headers=admin, json={"approved": True}).status_code
        == 200
    )
    check_records(
        client, provider, paths, 404
    )  # Old consent is not restored by reapproval.
    grant()
    assert client.get(paths[0], headers=provider).status_code == 200
    assert (
        db_session.query(AuthAuditLog)
        .filter(AuthAuditLog.event_type == "provider_approval_revoked")
        .count()
        == 1
    )


def test_access_management_role_boundaries_and_invalid_targets(client):
    patient = login_headers(client)
    doctor = login_headers(client, "doctor")
    admin = login_headers(client, "admin")
    for path in (
        "/api/v1/access/status",
        "/api/v1/access/providers",
        "/api/v1/access/grants",
        "/api/v1/access/patients",
    ):
        assert client.get(path).status_code == 401
    assert client.get("/api/v1/access/providers", headers=patient).status_code == 403
    assert client.get("/api/v1/access/grants", headers=doctor).status_code == 403
    assert (
        client.put(
            "/api/v1/access/grants",
            headers=doctor,
            json={"provider_email": "clinic@medassist.ai"},
        ).status_code
        == 403
    )
    assert client.delete("/api/v1/access/grants/2", headers=doctor).status_code == 403
    assert (
        client.put(
            "/api/v1/access/providers/1", headers=admin, json={"approved": True}
        ).status_code
        == 404
    )
    assert (
        client.put(
            "/api/v1/access/providers/99999", headers=admin, json={"approved": True}
        ).status_code
        == 404
    )
    assert (
        client.put(
            "/api/v1/access/grants",
            headers=patient,
            json={"provider_email": "admin@medassist.ai"},
        ).status_code
        == 404
    )
    assert (
        client.put(
            "/api/v1/access/grants",
            headers=patient,
            json={"provider_email": "not-an-email"},
        ).status_code
        == 422
    )
    assert (
        client.get("/api/v1/access/providers?limit=101", headers=admin).status_code
        == 422
    )
    first = client.get("/api/v1/access/providers?limit=1", headers=admin)
    second = client.get("/api/v1/access/providers?limit=1&offset=1", headers=admin)
    assert first.status_code == second.status_code == 200
    assert first.json()[0]["id"] != second.json()[0]["id"]
    assert first.headers["cache-control"] == "private, no-store"
    assert {
        row["id"] for row in client.get("/api/v1/access/grants", headers=patient).json()
    } == {2, 3}


def test_approved_provider_needs_new_patient_consent_for_all_report_creation(
    client, db_session
):
    owner = other_patient_headers(client)
    patient_id = client.get("/api/v1/auth/me", headers=owner).json()["id"]
    doctor = login_headers(client, "doctor")
    check = symptom_source(client, owner)
    risk = client.post(
        "/api/v1/risk/categorize", headers=owner, json={"symptoms": ["cough"]}
    ).json()
    requests = [
        ("disease-prediction", {"symptom_assessment_id": check["assessment_id"]}),
        ("risk-assessment", {"risk_assessment_id": risk["assessment_id"]}),
        ("patient-summary", {"patient_id": patient_id}),
    ]
    for kind, payload in requests:
        assert (
            client.post(
                f"/api/v1/reports/{kind}", headers=doctor, json=payload
            ).status_code
            == 404
        )
    assert (
        client.put(
            "/api/v1/access/grants",
            headers=owner,
            json={"provider_email": "doctor@medassist.ai"},
        ).status_code
        == 200
    )
    reports = []
    for kind, payload in requests:
        response = client.post(f"/api/v1/reports/{kind}", headers=doctor, json=payload)
        assert response.status_code == 201
        assert response.json()["patient_id"] == patient_id
        reports.append(response.json()["id"])
    assert all(
        row.patient_id == patient_id and row.generated_by == 2
        for row in db_session.query(HealthReport)
    )
    assert client.delete("/api/v1/access/grants/2", headers=owner).status_code == 204
    for kind, payload in requests:
        assert (
            client.post(
                f"/api/v1/reports/{kind}", headers=doctor, json=payload
            ).status_code
            == 404
        )
    for report_id in reports:
        assert (
            client.get(
                f"/api/v1/reports/{report_id}/download", headers=doctor
            ).status_code
            == 404
        )
        assert (
            client.get(f"/api/v1/reports/{report_id}", headers=owner).status_code == 200
        )
    assert db_session.query(HealthReport).count() == 3


@pytest.mark.parametrize("role", ["doctor", "clinic", "admin"])
def test_staff_cannot_create_orphaned_personal_assessments(client, db_session, role):
    headers = login_headers(client, role)
    posts = [
        (
            "/api/v1/symptoms/submit",
            {
                "symptoms": [
                    {"symptom_id": "cough", "severity": "mild", "duration_days": 1}
                ]
            },
        ),
        ("/api/v1/risk/categorize", {"symptoms": ["cough"]}),
        ("/api/v1/health-risk/calculate", {"symptoms": ["cough"]}),
        (
            "/api/v1/recommendations/comprehensive",
            {"predicted_disease": "Common cold", "symptoms": ["cough"]},
        ),
    ]
    for path, payload in posts:
        assert client.post(path, headers=headers, json=payload).status_code == 403, path
    for model in (SymptomSubmission, HealthRiskAssessment, RecommendationPlan):
        assert db_session.query(model).count() == 0


def test_existing_database_upgrade_preserves_users_and_does_not_approve_them(
    tmp_path, test_settings
):
    engine = create_engine(f"sqlite:///{tmp_path / 'existing.db'}")
    Base.metadata.tables["users"].create(engine)
    with Session(engine) as db:
        db.add_all(
            [
                User(
                    id=1,
                    email="existing-patient@example.com",
                    full_name="Existing patient",
                    hashed_password="existing-hash",
                    role="patient",
                ),
                User(
                    id=2,
                    email="existing-provider@example.com",
                    full_name="Existing provider",
                    hashed_password="existing-hash",
                    role="doctor",
                ),
            ]
        )
        db.commit()
    init_db(engine, test_settings)
    assert {"provider_approvals", "patient_access_grants"}.issubset(
        inspect(engine).get_table_names()
    )
    with Session(engine) as db:
        assert db.query(User).count() == 2
        assert db.get(User, 2).hashed_password == "existing-hash"
        assert (
            db.query(ProviderApproval).count()
            == db.query(PatientAccessGrant).count()
            == 0
        )
        with pytest.raises(HTTPException) as error:
            authorize_patient(db, db.get(User, 2), 1)
        assert error.value.status_code == 403
    engine.dispose()


def test_restarting_demo_seeding_does_not_restore_revoked_permissions(
    client, db_session
):
    admin = login_headers(client, "admin")
    doctor = login_headers(client, "doctor")
    assert (
        client.put(
            "/api/v1/access/providers/2", headers=admin, json={"approved": False}
        ).status_code
        == 200
    )
    seed_demo_users(db_session)
    assert (
        client.get("/api/v1/access/status", headers=doctor).json()["provider_approved"]
        is False
    )
    assert (
        client.get("/api/v1/medical-history/patient/1", headers=doctor).status_code
        == 403
    )


def test_trusted_admin_bootstrap_never_promotes_or_overwrites_existing_patient(
    db_session,
):
    with pytest.raises(ValueError):
        create_administrator(
            db_session, "Operator", "patient@medassist.ai", "Administrator@123"
        )
    assert db_session.get(User, 1).role == "patient"
    admin = create_administrator(
        db_session, "Separate operator", "operator@example.com", "Administrator@123"
    )
    assert admin.role == "admin"
    assert (
        db_session.query(AuthAuditLog)
        .filter(AuthAuditLog.event_type == "administrator_provisioned")
        .count()
        == 1
    )
