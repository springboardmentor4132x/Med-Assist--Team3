"""Authorization errors and successful personal responses must not be cached."""

from tests.report_helpers import login_headers


def test_private_headers_cover_auth_medical_records_errors_and_cors(client):
    owner = login_headers(client)
    doctor = login_headers(client, "doctor")
    checks = [
        client.get("/api/v1/auth/me", headers=owner),
        client.get("/api/v1/medical-history/me", headers=owner),
        client.get("/api/v1/symptoms/assessments/me", headers=owner),
        client.get("/api/v1/risk/assessments/me", headers=owner),
        client.get("/api/v1/recommendations/plans/me", headers=owner),
        client.get("/api/v1/reports", headers=owner),
        client.get("/api/v1/auth/me"),
        client.get("/api/v1/access/providers", headers=owner),
    ]
    assert [response.status_code for response in checks] == [200] * 6 + [401, 403]
    assert client.delete("/api/v1/access/grants/2", headers=owner).status_code == 204
    blocked = client.get("/api/v1/medical-history/patient/1", headers=doctor)
    assert blocked.status_code == 404
    cors = client.get(
        "/api/v1/medical-history/me",
        headers={**owner, "Origin": "http://localhost:5173"},
    )
    assert cors.headers["access-control-allow-origin"] == "http://localhost:5173"
    for response in [*checks, blocked, cors]:
        assert response.headers["cache-control"] == "private, no-store"
        assert "authorization" in response.headers["vary"].lower()
