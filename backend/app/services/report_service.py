"""Generate reports from authorized server records and preserve their contents."""
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HealthReport, HealthRiskAssessment, SymptomSubmission, User, UserRole
from app.schemas.disease_prediction import ComprehensivePredictionResponse
from app.schemas.reports import ReportDetail, ReportListItem
from app.schemas.risk_categorization import RiskCategorizationResponse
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


def risk_record_data(source: HealthRiskAssessment) -> dict[str, Any]:
    context = deepcopy(source.input_context or {})
    snapshot = context.get("assessment_snapshot")
    if snapshot is not None:
        try:
            snapshot = RiskCategorizationResponse.model_validate(snapshot).model_dump(mode="json")
        except ValidationError as exc:
            raise HTTPException(409, "The saved risk snapshot is incomplete. Run a new risk assessment before reporting it.") from exc
        snapshot["assessment_id"] = source.id
    category = (snapshot or {}).get("risk_category") or context.get("risk_category")
    if not category and source.status.startswith("categorized:"):
        category = source.status.split(":", 1)[1].title()
    return {
        "assessment": snapshot, "snapshot_complete": snapshot is not None,
        "recorded_score": source.risk_score, "recorded_category": category,
        "recorded_status": source.status, "contributing_factors": deepcopy(source.contributing_factors or []),
        "input_context": context,
    }


def risk_report_sections(data: dict[str, Any]) -> list[dict]:
    risk = data["assessment"] or {}
    sections = [section("Care priority", [
        field("Recorded risk category", data["recorded_category"]),
        field("Recorded score", f"{data['recorded_score']}/100" if data["recorded_score"] is not None else None),
        field("Care priority", risk.get("care_priority")),
        field("Response window", risk.get("response_window")),
        field("Where to seek care", risk.get("recommended_care_setting")),
        field("Record completeness", "Full assessment snapshot" if data["snapshot_complete"] else "Legacy record: a full assessment was not saved. Missing details have not been reconstructed or estimated."),
    ])]
    if data["snapshot_complete"]:
        emergency = risk["emergency_assessment"]
        severity = risk["severity_evaluation"]
        calculation = risk["health_risk_calculation"]
        sections.extend([
            section("Emergency assessment", [
                field("Emergency flag at assessment", "Emergency identified" if emergency["is_emergency"] else "No emergency identified by the assessment"),
                field("Triage summary", emergency["triage_summary"]),
                field("Immediate actions", "\n".join(emergency["immediate_actions"]) or "No immediate actions recorded"),
                field("Escalation reason", risk.get("escalation_reason")),
            ]),
            section("Symptoms and severity", [field("Overall severity", severity["severity_grade"]),
                *[field(item["display_name"], f"{item['reported_intensity']}; {item['duration_days']} day(s); weighted score {item['weighted_severity_score']}") for item in severity["symptom_details"]]]),
            section("Risk calculation", [
                field("Method", calculation.get("method")), field("Limitations", calculation.get("message")),
                *[field(item["domain"], f"{item['raw_score']}/100; weight {item['weight_percent']}%; {item['summary']}") for item in risk["domain_breakdown"]],
            ]),
            section("Care and monitoring steps", [field(f"Step {index + 1}", step) for index, step in enumerate(risk["preventive_next_steps"])]),
        ])
    else:
        sections.append(section("Saved contributing factors", [field(item.get("factor", "Factor"), item.get("details", item.get("points"))) for item in data["contributing_factors"]]))
    vitals = data["input_context"].get("request_snapshot", {}).get("vitals") or {}
    if vitals:
        labels = {"heart_rate": "Heart rate (bpm)", "spo2": "Oxygen saturation (%)", "systolic_bp": "Systolic blood pressure (mmHg)", "diastolic_bp": "Diastolic blood pressure (mmHg)", "temperature": "Temperature (C)", "respiratory_rate": "Respiratory rate (breaths/min)"}
        sections.append(section("Measurements at assessment", [field(labels.get(key, key.replace("_", " ").title()), value) for key, value in vitals.items() if value is not None]))
    return sections


def create_risk_report(db: Session, actor: User, assessment_id: int) -> ReportDetail:
    source = db.get(HealthRiskAssessment, assessment_id)
    if source is None:
        raise HTTPException(404, "Risk assessment not found.")
    patient = authorize_patient(db, actor, source.user_id)
    data = risk_record_data(source)
    return save_report(db, actor, patient, "risk_assessment", "Risk assessment report", [
        {"kind": "risk_assessment", "id": source.id, "recorded_at": utc_iso(source.created_at),
         "note": "Uses the saved assessment. This report does not calculate a new risk score."},
    ], risk_report_sections(data), data)
