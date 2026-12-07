"""Generate reports from authorized server records and preserve their contents."""
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HealthReport, SymptomSubmission, User, UserRole
from app.schemas.disease_prediction import ComprehensivePredictionResponse
from app.schemas.reports import ReportDetail, ReportListItem
from app.services.disease_ml_service import PredictionModelUnavailable, predict_comprehensive_assessment

REPORT_DISCLAIMER = (
    "Educational guidance only. This report cannot confirm a diagnosis or replace professional medical care. "
    "Clinical accuracy has not been established. Benchmark scores and symptom alignment are not the probability that a diagnosis is correct."
)
PROVIDER_ROLES = {UserRole.DOCTOR.value, UserRole.CLINIC.value, UserRole.ADMIN.value}


def utc_iso(value: datetime) -> str:
    """SQLite drops timezone information; all persisted application times are UTC."""
    return (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)).isoformat()


def authorize_patient(db: Session, actor: User, patient_id: int) -> User:
    # Match existing medical-history provider access; hide other patients from patients.
    if actor.id != patient_id and actor.role not in PROVIDER_ROLES:
        raise HTTPException(404, "Patient record not found.")
    patient = db.get(User, patient_id)
    if patient is None or patient.role != UserRole.PATIENT.value:
        raise HTTPException(404, "Patient record not found.")
    return patient


def field(label: str, value: Any) -> dict[str, str]:
    return {"label": label, "value": str(value) if value is not None else "Not recorded"}


def section(title: str, fields: list[dict[str, str]]) -> dict[str, Any]:
    return {"title": title, "fields": fields}


def list_text(values: list[Any] | None) -> str:
    return "; ".join(str(value) for value in values) if values else "None recorded"


def serialize_report(record: HealthReport) -> ReportDetail:
    return ReportDetail(
        id=record.id, patient_id=record.patient_id, report_type=record.report_type,
        title=record.title, created_at=utc_iso(record.created_at), **record.payload,
    )


def save_report(db: Session, actor: User, patient: User, report_type: str, title: str,
                sources: list[dict], sections: list[dict], data: dict) -> ReportDetail:
    payload = {
        "schema_version": 1, "clinical_validation": False, "clinical_disclaimer": REPORT_DISCLAIMER,
        "patient": {"id": patient.id, "full_name": patient.full_name},
        "sources": sources, "sections": sections, "data": deepcopy(data),
    }
    record = HealthReport(patient_id=patient.id, generated_by=actor.id, report_type=report_type,
                          title=title, payload=payload)
    db.add(record)
    db.commit()
    db.refresh(record)
    return serialize_report(record)


def get_report(db: Session, actor: User, report_id: str) -> ReportDetail:
    record = db.get(HealthReport, report_id)
    if record is None:
        raise HTTPException(404, "Report not found.")
    authorize_patient(db, actor, record.patient_id)
    return serialize_report(record)


def list_reports(db: Session, actor: User, patient_id: int, report_type: str | None,
                 limit: int, offset: int) -> list[ReportListItem]:
    authorize_patient(db, actor, patient_id)
    query = select(HealthReport).where(HealthReport.patient_id == patient_id)
    if report_type:
        query = query.where(HealthReport.report_type == report_type)
    records = db.scalars(query.order_by(HealthReport.created_at.desc(), HealthReport.id.desc())
                         .offset(offset).limit(limit)).all()
    return [ReportListItem(id=row.id, patient_id=row.patient_id, report_type=row.report_type,
                           title=row.title, created_at=utc_iso(row.created_at)) for row in records]


def create_disease_report(db: Session, actor: User, assessment_id: int) -> ReportDetail:
    source = db.get(SymptomSubmission, assessment_id)
    if source is None:
        raise HTTPException(404, "Symptom assessment not found.")
    patient = authorize_patient(db, actor, source.user_id)
    symptoms = source.symptoms or []
    if not symptoms:
        raise HTTPException(409, "This saved assessment contains no symptoms.")
    try:
        prediction = ComprehensivePredictionResponse.model_validate(
            predict_comprehensive_assessment([item["symptom_id"] for item in symptoms])
        ).model_dump(mode="json")
    except PredictionModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    classification = prediction["classification"]
    confidence = prediction["confidence"]
    sections = [
        section("Possible condition", [
            field("Possible condition", classification["display_name"]),
            field("About this condition", classification["description"]),
            field("Summary", prediction["clinical_summary"]),
            field("Symptom alignment", f"{confidence['confidence_percent']}/100 ({confidence['confidence_level']}); not a disease probability"),
            field("Interpretation", confidence["clinical_recommendation"]),
        ]),
        section("Symptoms used", [field(item["name"], f"{item['severity'].title()}; {item['duration_days']} day(s)") for item in symptoms]),
        section("Benchmark candidate scores", [field(item["display_name"], f"{item['probability_percent']}% benchmark model score") for item in prediction["probabilities"]]),
        section("Model information", [field(key.replace("_", " ").title(), value) for key, value in prediction["model_information"].items()]),
    ]
    return save_report(db, actor, patient, "disease_prediction", "Disease prediction report", [
        {"kind": "symptom_assessment", "id": source.id, "recorded_at": utc_iso(source.created_at),
         "note": "Prediction generated at report creation from these saved symptoms. It is not a recovery of an earlier unsaved prediction."},
    ], sections, {"prediction": prediction, "symptoms": deepcopy(symptoms),
                  "medical_history_at_symptom_check": deepcopy(source.medical_history_context)})
