"""Fail the provider build before publishing an unusable application.

This check reads deployment configuration, bundled artifacts and PostgreSQL.
It never creates tables, seeds accounts or prints configuration values.
"""
from __future__ import annotations

import os
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(PROJECT_ROOT))
    os.environ["VERCEL"] = "1"
    os.environ.setdefault("PGCONNECT_TIMEOUT", "10")
    phase = "production startup"
    hint = (
        "Check ENVIRONMENT=production, DEBUG=false, SEED_DEMO_USERS=false, "
        "a private JWT_SECRET_KEY of at least 32 characters and a PostgreSQL DATABASE_URL."
    )
    engine = None
    try:
        # Reuse the actual serverless entrypoint and its security checks.
        import main as entrypoint

        phase = "frontend bundle"
        hint = "Run the root production build and include frontend/dist/index.html, its assets and public/assets."
        bundle = PROJECT_ROOT / "frontend" / "dist"
        assets = list((bundle / "assets").glob("*"))
        if not (bundle / "index.html").is_file() or not any(asset.suffix == ".js" for asset in assets):
            raise RuntimeError("Frontend bundle is incomplete")
        for asset in assets:
            if asset.is_file() and asset.read_bytes() != (PROJECT_ROOT / "public" / "assets" / asset.name).read_bytes():
                raise RuntimeError("Published frontend assets differ from the build")

        phase = "prediction model"
        hint = "Include the verified model artifacts and install the pinned runtime requirements."
        from app.services.disease_ml_service import DiseaseMLClassifier

        classifier = DiseaseMLClassifier.get_instance()
        classifier.predict_probabilities(["cough", "high_fever"])

        phase = "PostgreSQL connection"
        hint = "Check the database integration, DATABASE_URL, TLS requirements and database availability."
        from sqlalchemy import text
        from app.db.session import engine

        with engine.connect() as connection:
            if connection.execute(text("SELECT 1")).scalar_one() != 1:
                raise RuntimeError("Database did not answer the readiness query")
        print(f"Deployment checks passed: production startup, frontend, {len(classifier.classes)} model classes and PostgreSQL.")
        return 0
    except Exception as error:
        # Driver and settings exceptions can contain passwords or connection URLs.
        # Report only the phase, exception type and a fixed remediation message.
        print(f"Deployment check failed during {phase} ({type(error).__name__}). {hint}", file=sys.stderr)
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
