"""One authorization policy for every patient-data surface."""

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models import (
    AuthAuditLog,
    PatientAccessGrant,
    ProviderApproval,
    User,
    UserRole,
)
from app.schemas.patient_access import (
    PatientAccessSummary,
    ProviderGrantSummary,
    ProviderSummary,
)
from app.services.auth_service import RequestContext

PROVIDER_ROLES = {UserRole.DOCTOR.value, UserRole.CLINIC.value}


def provider_is_approved(db: Session, provider_id: int) -> bool:
    approval = db.get(ProviderApproval, provider_id)
    return approval is not None and approval.approved


def require_approved_provider(db: Session, actor: User) -> None:
    if (
        actor.role not in PROVIDER_ROLES
        or not actor.is_active
        or not provider_is_approved(db, actor.id)
    ):
        raise HTTPException(
            403,
            "Your provider account requires administrator approval before viewing patient records.",
        )


def authorize_patient(db: Session, actor: User, patient_id: int) -> User:
    if actor.role in PROVIDER_ROLES:
        require_approved_provider(db, actor)
        grant = db.get(PatientAccessGrant, (patient_id, actor.id))
        if grant is None or not grant.active:
            raise HTTPException(
                404, "Patient record not found or access has not been granted."
            )
    elif actor.role != UserRole.ADMIN.value and (
        actor.role != UserRole.PATIENT.value or actor.id != patient_id
    ):
        raise HTTPException(404, "Patient record not found.")
    patient = db.get(User, patient_id)
    if (
        patient is None
        or patient.role != UserRole.PATIENT.value
        or (actor.role in PROVIDER_ROLES and not patient.is_active)
    ):
        raise HTTPException(404, "Patient record not found.")
    return patient


def _upsert(db: Session, model, keys: list[str], values: dict) -> None:
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    stmt = insert(model).values(**values)
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=keys,
            set_={key: value for key, value in values.items() if key not in keys},
        )
    )
    db.flush()
    # Upserts can replace rows already present in this request's identity map.
    db.expire_all()


def _audit(
    db: Session, actor: User, context: RequestContext, event: str, detail: str
) -> None:
    db.add(
        AuthAuditLog(
            user_id=actor.id,
            email=actor.email,
            event_type=event,
            success=True,
            detail=detail,
            ip_address=(context.ip_address or "")[:64] or None,
            user_agent=(context.user_agent or "")[:255] or None,
        )
    )


def provider_summary(db: Session, provider: User) -> ProviderSummary:
    return ProviderSummary(
        id=provider.id,
        full_name=provider.full_name,
        email=provider.email,
        role=provider.role,
        provider_approved=provider_is_approved(db, provider.id),
    )


def list_providers(db: Session, limit: int, offset: int) -> list[ProviderSummary]:
    rows = db.execute(
        select(User, func.coalesce(ProviderApproval.approved, False))
        .outerjoin(ProviderApproval, ProviderApproval.provider_id == User.id)
        .where(User.role.in_(PROVIDER_ROLES), User.is_active.is_(True))
        .order_by(User.id)
        .offset(offset)
        .limit(limit)
    ).all()
    return [
        ProviderSummary(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            provider_approved=approved,
        )
        for user, approved in rows
    ]


def set_provider_approval(
    db: Session, actor: User, provider_id: int, approved: bool, context: RequestContext
) -> ProviderSummary:
    if actor.role != UserRole.ADMIN.value:
        raise HTTPException(403, "Administrator access is required.")
    provider = db.get(User, provider_id)
    if (
        provider is None
        or provider.role not in PROVIDER_ROLES
        or not provider.is_active
    ):
        raise HTTPException(404, "Provider account not found.")
    now = datetime.now(timezone.utc)
    _upsert(
        db,
        ProviderApproval,
        ["provider_id"],
        {
            "provider_id": provider.id,
            "approved": approved,
            "approved_by": actor.id,
            "updated_at": now,
        },
    )
    if not approved:
        # A later approval must not silently restore earlier patient permissions.
        db.execute(
            update(PatientAccessGrant)
            .where(PatientAccessGrant.provider_id == provider.id)
            .values(active=False, updated_at=now)
        )
    _audit(
        db,
        actor,
        context,
        "provider_approved" if approved else "provider_approval_revoked",
        f"Provider account #{provider.id}; approval {'granted' if approved else 'revoked'}.",
    )
    db.commit()
    return provider_summary(db, provider)


def grant_patient_access(
    db: Session, actor: User, provider_email: str, context: RequestContext
) -> ProviderGrantSummary:
    if actor.role != UserRole.PATIENT.value:
        raise HTTPException(
            403, "Only a patient can grant access to their own records."
        )
    provider = db.scalar(
        select(User).where(
            User.email == provider_email.lower(),
            User.is_active.is_(True),
            User.role.in_(PROVIDER_ROLES),
        )
    )
    approval = (
        None
        if provider is None
        else db.scalar(
            select(ProviderApproval)
            .where(ProviderApproval.provider_id == provider.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    )
    if provider is None or approval is None or not approval.approved:
        raise HTTPException(
            404, "No approved provider was found for that email address."
        )
    now = datetime.now(timezone.utc)
    _upsert(
        db,
        PatientAccessGrant,
        ["patient_id", "provider_id"],
        {
            "patient_id": actor.id,
            "provider_id": provider.id,
            "active": True,
            "updated_at": now,
        },
    )
    _audit(
        db,
        actor,
        context,
        "patient_access_granted",
        f"Granted provider #{provider.id} access to own records.",
    )
    db.commit()
    return ProviderGrantSummary(
        **provider_summary(db, provider).model_dump(), granted_at=now
    )


def revoke_patient_access(
    db: Session, actor: User, provider_id: int, context: RequestContext
) -> None:
    if actor.role != UserRole.PATIENT.value:
        raise HTTPException(
            403, "Only a patient can revoke access to their own records."
        )
    db.execute(
        update(PatientAccessGrant)
        .where(
            PatientAccessGrant.patient_id == actor.id,
            PatientAccessGrant.provider_id == provider_id,
        )
        .values(active=False, updated_at=datetime.now(timezone.utc))
    )
    _audit(
        db,
        actor,
        context,
        "patient_access_revoked",
        f"Revoked provider #{provider_id} access to own records.",
    )
    db.commit()


def list_patient_grants(
    db: Session, actor: User, limit: int, offset: int
) -> list[ProviderGrantSummary]:
    if actor.role != UserRole.PATIENT.value:
        raise HTTPException(403, "Patient access is required.")
    rows = db.execute(
        select(User, PatientAccessGrant.updated_at)
        .join(PatientAccessGrant, User.id == PatientAccessGrant.provider_id)
        .join(ProviderApproval, ProviderApproval.provider_id == User.id)
        .where(
            PatientAccessGrant.patient_id == actor.id,
            PatientAccessGrant.active.is_(True),
            ProviderApproval.approved.is_(True),
            User.is_active.is_(True),
            User.role.in_(PROVIDER_ROLES),
        )
        .order_by(User.id)
        .offset(offset)
        .limit(limit)
    ).all()
    return [
        ProviderGrantSummary(
            id=provider.id,
            full_name=provider.full_name,
            email=provider.email,
            role=provider.role,
            provider_approved=True,
            granted_at=granted_at,
        )
        for provider, granted_at in rows
    ]


def list_authorized_patients(
    db: Session, actor: User, limit: int, offset: int
) -> list[PatientAccessSummary]:
    require_approved_provider(db, actor)
    patients = db.scalars(
        select(User)
        .join(PatientAccessGrant, User.id == PatientAccessGrant.patient_id)
        .where(
            PatientAccessGrant.provider_id == actor.id,
            PatientAccessGrant.active.is_(True),
            User.role == UserRole.PATIENT.value,
            User.is_active.is_(True),
        )
        .order_by(User.id)
        .offset(offset)
        .limit(limit)
    ).all()
    return [
        PatientAccessSummary(id=patient.id, full_name=patient.full_name)
        for patient in patients
    ]
