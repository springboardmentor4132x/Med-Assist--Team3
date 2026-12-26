"""Validate provider URLs and fail closed on unsafe Vercel configuration."""
import os
from pathlib import Path
import subprocess
import sys

import pytest
from sqlalchemy.pool import NullPool

from app.db.session import create_db_engine


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_provider_postgres_urls_use_installed_driver_and_preserve_tls(monkeypatch, scheme):
    monkeypatch.setenv("VERCEL", "1")
    engine = create_db_engine(f"{scheme}://demo:example@localhost/medassist?sslmode=require")
    try:
        assert engine.url.drivername == "postgresql+psycopg"
        assert engine.url.query["sslmode"] == "require"
        assert isinstance(engine.pool, NullPool)
    finally:
        engine.dispose()


@pytest.mark.parametrize(("database_url", "environment", "expected_error"), [
    ("sqlite:///:memory:", "production", "persistent PostgreSQL DATABASE_URL"),
    ("postgresql://demo:example@localhost/medassist", "development", "ENVIRONMENT=production"),
])
def test_vercel_entry_rejects_unsafe_configuration(database_url, environment, expected_error):
    variables = {**os.environ, "VERCEL": "1", "ENVIRONMENT": environment, "DEBUG": "false",
                 "JWT_SECRET_KEY": "test-vercel-only-secret-with-more-than-32-characters",
                 "SEED_DEMO_USERS": "false", "DATABASE_URL": database_url}
    result = subprocess.run([sys.executable, "-c", "import main"],
                            cwd=Path(__file__).resolve().parents[2], env=variables,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode != 0
    assert expected_error in result.stderr


def test_vercel_entry_exports_application_without_connecting_during_build():
    variables = {**os.environ, "VERCEL": "1", "ENVIRONMENT": "production", "DEBUG": "false",
                 "JWT_SECRET_KEY": "test-vercel-only-secret-with-more-than-32-characters",
                 "SEED_DEMO_USERS": "false", "DATABASE_URL": "postgresql://demo:example@localhost/medassist"}
    result = subprocess.run([sys.executable, "-c", "import main; print(main.app.title)"],
                            cwd=Path(__file__).resolve().parents[2], env=variables,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert "MedAssist AI" in result.stdout


@pytest.mark.parametrize("overrides", [
    {"JWT_SECRET_KEY": ""},
    {"DATABASE_URL": "sqlite:///:memory:"},
    {"DEBUG": "true"},
    {"SEED_DEMO_USERS": "true"},
])
def test_provider_build_rejects_unsafe_settings_without_printing_secrets(overrides):
    private_value = "do-not-print-this-test-secret-1234567890"
    variables = {**os.environ, "ENVIRONMENT": "production", "DEBUG": "false",
                 "JWT_SECRET_KEY": private_value, "SEED_DEMO_USERS": "false",
                 "DATABASE_URL": f"postgresql://qa:{private_value}@localhost/medassist", **overrides}
    result = subprocess.run([sys.executable, "scripts/check_deployment.py"],
                            cwd=Path(__file__).resolve().parents[2], env=variables,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    assert "Deployment check failed during production startup" in result.stderr
    assert "Traceback" not in result.stderr
    assert private_value not in result.stdout + result.stderr
