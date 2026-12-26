"""Vercel entrypoint serving the existing API and built React application."""
from pathlib import Path
import os
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

if os.environ.get("VERCEL") == "1":
    # Preview deployments need the same account protections as production.
    os.environ.setdefault("ENVIRONMENT", "production")
    os.environ.setdefault("DEBUG", "false")
    os.environ.setdefault("SEED_DEMO_USERS", "false")

from app.core.config import get_settings

settings = get_settings()
if os.environ.get("VERCEL") == "1":
    settings.validate_security()
    if settings.ENVIRONMENT != "production" or settings.DEBUG:
        raise RuntimeError("Vercel requires ENVIRONMENT=production and DEBUG=false.")
    if not settings.DATABASE_URL.startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
        raise RuntimeError("Configure a persistent PostgreSQL DATABASE_URL for Vercel.")

from app.main import app
from app.frontend import mount_frontend

mount_frontend(app, PROJECT_ROOT / "frontend" / "dist")
