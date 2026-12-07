"""Shared authenticated source creation for report workflow tests."""
from fastapi.testclient import TestClient


def login_headers(client: TestClient, role: str = "patient") -> dict[str, str]:
    passwords = {"patient": "Patient@123", "doctor": "Doctor@123", "clinic": "Clinic@123", "admin": "Admin@123"}
    response = client.post("/api/v1/auth/login", json={"email": f"{role}@medassist.ai", "password": passwords[role]})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def other_patient_headers(client: TestClient) -> dict[str, str]:
    response = client.post("/api/v1/auth/register", json={"full_name": "Other patient", "email": "other-reports@example.com", "password": "Reports@123", "role": "patient"})
    assert response.status_code == 201
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def symptom_source(client: TestClient, headers: dict[str, str]) -> dict:
    response = client.post("/api/v1/symptoms/submit", headers=headers, json={"symptoms": [{"symptom_id": "cough", "severity": "moderate", "duration_days": 2}]})
    assert response.status_code == 201
    return response.json()
