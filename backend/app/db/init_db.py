"""Database table initialization and development demo user seeding."""

from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password
from app.db.session import Base, SessionLocal
from app.models import PatientAccessGrant, ProviderApproval, User, UserRole

DEMO_ACCOUNTS: tuple[dict[str, str], ...] = (
    {
        "email": "patient@medassist.ai",
        "full_name": "Aarav Sharma",
        "password": "Patient@123",
        "role": UserRole.PATIENT.value,
    },
    {
        "email": "doctor@medassist.ai",
        "full_name": "Dr. Meera Nair",
        "password": "Doctor@123",
        "role": UserRole.DOCTOR.value,
    },
    {
        "email": "clinic@medassist.ai",
        "full_name": "City Care Clinic",
        "password": "Clinic@123",
        "role": UserRole.CLINIC.value,
    },
    {
        "email": "admin@medassist.ai",
        "full_name": "MedAssist System Admin",
        "password": "Admin@123",
        "role": UserRole.ADMIN.value,
    },
)


def seed_demo_users(db: Session) -> None:
    """Create development-only demo accounts if they do not yet exist."""
    existing_emails = set(db.scalars(select(User.email)).all())
    created = False
    created_emails: set[str] = set()
    for account in DEMO_ACCOUNTS:
        if account["email"] in existing_emails:
            continue
        db.add(
            User(
                email=account["email"],
                full_name=account["full_name"],
                hashed_password=hash_password(account["password"]),
                role=account["role"],
                is_active=True,
            )
        )
        created = True
        created_emails.add(account["email"])
    if created:
        db.commit()
        # Only newly seeded, local demonstration providers receive sample access.
        # Existing approvals and revoked permissions are never reset on startup.
        users = {user.email: user for user in db.scalars(select(User).where(User.email.in_(
            [account["email"] for account in DEMO_ACCOUNTS])))}
        admin = users.get("admin@medassist.ai")
        patient = users.get("patient@medassist.ai")
        if admin and patient and admin.role == "admin" and patient.role == "patient":
            for email in created_emails:
                provider = users[email]
                if provider.role in {"doctor", "clinic"}:
                    db.add(ProviderApproval(provider_id=provider.id, approved=True, approved_by=admin.id))
                    db.add(PatientAccessGrant(patient_id=patient.id, provider_id=provider.id, active=True))
            db.commit()


def init_db(db_engine: Engine, settings: Settings) -> None:
    """Ensure all database tables exist and optionally seed dev demo users."""
    with db_engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            # Multiple serverless instances can start together on a new database.
            # Hold one transaction-scoped lock through schema checks and creation.
            connection.exec_driver_sql("SELECT pg_advisory_xact_lock(71684012025)")
        Base.metadata.create_all(bind=connection)
    if settings.ENVIRONMENT == "development" and settings.SEED_DEMO_USERS:
        with SessionLocal() as db:
            seed_demo_users(db)

