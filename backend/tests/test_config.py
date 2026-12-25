"""Exercise configuration through real environment and dotenv sources."""
import pytest

from app.core.config import Settings


@pytest.mark.parametrize("value", [
    "http://localhost:5173, http://localhost:3000,",
    '["http://localhost:5173", "http://localhost:3000"]',
])
def test_cors_origins_from_environment(monkeypatch, value):
    monkeypatch.setenv("CORS_ORIGINS", value)
    assert Settings(_env_file=None).CORS_ORIGINS == [
        "http://localhost:5173", "http://localhost:3000",
    ]


def test_cors_origins_from_dotenv(tmp_path, monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_text("CORS_ORIGINS=http://localhost:5173,http://localhost:3000\n")
    assert Settings(_env_file=dotenv).CORS_ORIGINS == [
        "http://localhost:5173", "http://localhost:3000",
    ]
