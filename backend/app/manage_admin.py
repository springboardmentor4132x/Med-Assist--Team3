"""Trusted operator bootstrap: python -m app.manage_admin --email ... --full-name ..."""

import argparse
from getpass import getpass

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.init_db import init_db
from app.db.session import SessionLocal, engine
from app.models import AuthAuditLog, User, UserRole
from app.schemas.auth import RegisterRequest


def create_administrator(
    db: Session, full_name: str, email: str, password: str
) -> User:
    """Create a separate admin; never silently promote or overwrite an existing user."""
    request = RegisterRequest(
        full_name=full_name, email=email, password=password, role=UserRole.ADMIN
    )
    if db.scalar(select(User.id).where(User.email == request.email)) is not None:
        raise ValueError(
            "That email is already registered. Use a separate administrator email address."
        )
    user = User(
        full_name=request.full_name,
        email=str(request.email),
        role=UserRole.ADMIN.value,
        hashed_password=hash_password(request.password),
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.add(
        AuthAuditLog(
            user_id=user.id,
            email=user.email,
            event_type="administrator_provisioned",
            success=True,
            detail="Separate administrator account created by a trusted database operator.",
        )
    )
    db.commit()
    return user


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a separate administrator using the configured database."
    )
    parser.add_argument("--email", required=True)
    parser.add_argument("--full-name", required=True)
    args = parser.parse_args()
    try:
        settings = get_settings()
        # This trusted database command never serves HTTP or issues JWTs. Keep
        # the signing key private in the web runtime, and never seed demo users.
        if settings.SEED_DEMO_USERS:
            raise RuntimeError(
                "Disable demo seeding before administrator provisioning."
            )
        if (
            settings.ENVIRONMENT == "production"
            and not settings.DATABASE_URL.startswith(
                ("postgres://", "postgresql://", "postgresql+psycopg://")
            )
        ):
            raise RuntimeError(
                "Production provisioning requires the intended PostgreSQL database."
            )
        password = getpass("Administrator password: ")
        if password != getpass("Confirm administrator password: "):
            print("Passwords do not match.")
            return 1
        init_db(engine, settings)
        with SessionLocal() as db:
            create_administrator(db, args.full_name, args.email, password)
    except ValueError:
        print(
            "Administrator was not created. Check the name, email and password policy, and use an unregistered email."
        )
        return 1
    except (SQLAlchemyError, RuntimeError):
        print(
            "Administrator was not created. Verify the database/environment configuration and disable demo seeding."
        )
        return 1
    print(
        "Administrator created. Sign in and open Patient access to review provider accounts."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
