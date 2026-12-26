"""The operator CLI uses database authorization, not the web signing key."""

from unittest.mock import Mock

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app import manage_admin
from app.core.config import DEFAULT_DEV_JWT_SECRET, Settings
from app.models import User


@pytest.mark.parametrize(
    "environment,database_url,seed,expected",
    [
        ("production", "postgresql://localhost/not-accessed", False, 0),
        ("production", "sqlite:///:memory:", False, 1),
        ("production", "postgresql://localhost/not-accessed", True, 1),
        ("development", "postgresql://localhost/not-accessed", True, 1),
        ("development", "sqlite:///:memory:", False, 0),
    ],
)
def test_operator_cli_never_needs_runtime_jwt_or_seeds_defaults(
    db_session,
    monkeypatch,
    capsys,
    environment,
    database_url,
    seed,
    expected,
):
    settings = Settings(
        ENVIRONMENT=environment,
        DATABASE_URL=database_url,
        JWT_SECRET_KEY=DEFAULT_DEV_JWT_SECRET,
        DEBUG=False,
        SEED_DEMO_USERS=seed,
    )
    if environment == "production":
        with pytest.raises(RuntimeError):
            settings.validate_security()  # The actual web runtime still rejects its default signing key.
    monkeypatch.setattr(manage_admin, "get_settings", lambda: settings)
    initialize = Mock()
    password_prompt = Mock(return_value="SyntheticOperator9")
    monkeypatch.setattr(manage_admin, "init_db", initialize)
    monkeypatch.setattr(manage_admin, "getpass", password_prompt)
    monkeypatch.setattr(manage_admin, "engine", db_session.get_bind())
    monkeypatch.setattr(
        manage_admin, "SessionLocal", sessionmaker(bind=db_session.get_bind())
    )
    monkeypatch.setattr(
        "sys.argv",
        [
            "manage_admin",
            "--email",
            "cli-operator@example.com",
            "--full-name",
            "Synthetic operator",
        ],
    )
    assert manage_admin.main() == expected
    account = db_session.scalar(
        select(User).where(User.email == "cli-operator@example.com")
    )
    assert (account is not None) is (expected == 0)
    assert db_session.get(User, 1).role == "patient"
    if expected == 0:
        assert account.role == "admin"
        initialize.assert_called_once()
        assert password_prompt.call_count == 2
    else:
        initialize.assert_not_called()
        password_prompt.assert_not_called()
    output = capsys.readouterr().out
    assert "SyntheticOperator9" not in output and DEFAULT_DEV_JWT_SECRET not in output
