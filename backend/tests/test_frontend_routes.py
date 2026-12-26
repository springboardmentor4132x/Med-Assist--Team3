"""The single-origin deployment must preserve API errors and SPA deep links."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.frontend import mount_frontend


@pytest.fixture
def web_client(tmp_path: Path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text('<html><div id="root">MedAssist</div></html>')
    (tmp_path / "assets" / "app-test.js").write_text('console.log("MedAssist")')
    application = FastAPI()

    @application.get("/health")
    def health():
        return {"status": "healthy"}

    @application.get("/api/v1/example")
    def example():
        return {"example": True}

    mount_frontend(application, tmp_path)
    with TestClient(application) as client:
        yield client


@pytest.mark.parametrize("route", ["/", "/dashboard", "/reports", "/analytics", "/medical-history"])
def test_direct_page_navigation_returns_spa(web_client, route):
    response = web_client.get(route)
    assert response.status_code == 200
    assert 'id="root"' in response.text
    assert response.headers["cache-control"] == "no-cache"
    assert web_client.head(route).status_code == 200


def test_api_and_assets_keep_their_own_responses(web_client):
    assert web_client.get("/health").json() == {"status": "healthy"}
    assert web_client.get("/api/v1/example").json() == {"example": True}
    assert web_client.get("/assets/app-test.js").text == 'console.log("MedAssist")'
    missing_api = web_client.get("/api/v1/not-a-route")
    assert missing_api.status_code == 404 and "application/json" in missing_api.headers["content-type"]
    assert web_client.get("/assets/not-found.js").status_code == 404
    assert web_client.get("/.env").status_code == 404
    assert web_client.get("/unknown.js").status_code == 404


def test_missing_frontend_build_is_visible_without_hiding_api(tmp_path):
    application = FastAPI()
    mount_frontend(application, tmp_path)
    with TestClient(application) as client:
        assert client.get("/dashboard").status_code == 503
