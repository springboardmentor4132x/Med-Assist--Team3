"""Generate reports from authorized server records and preserve their contents."""
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import HealthReport, HealthRiskAssessment, MedicalHistory, RecommendationPlan, SymptomSubmission, User
from app.schemas.disease_prediction import ComprehensivePredictionResponse
from app.schemas.reports import ReportDetail, ReportListItem, ReportSourceItem
from app.schemas.symptoms import ValidatedSymptom
from app.schemas.risk_categorization import RiskCategorizationResponse
from app.schemas.medical_history import MedicalHistoryResponse
from app.schemas.emergency import VitalSignsInput
from app.services.patient_access_service import authorize_patient
from app.services.disease_ml_service import PredictionModelUnavailable, predict_comprehensive_assessment

REPORT_DISCLAIMER = (
    "Educational guidance only. This report cannot confirm a diagnosis or replace professional medical care. "
    "Clinical accuracy has not been established. Benchmark scores and symptom alignment are not the probability that a diagnosis is correct."
)


def utc_iso(value: datetime) -> str:
    """SQLite drops timezone information; all persisted application times are UTC."""
    return (value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)).isoformat()


def field(label: str, value: Any) -> dict[str, str]:
    return {"label": label, "value": str(value) if value is not None else "Not recorded"}


def section(title: str, fields: list[dict[str, str]]) -> dict[str, Any]:
    return {"title": title, "fields": fields}


def list_text(values: list[Any] | None) -> str:
    return "; ".join(str(value) for value in values) if values else "None recorded"


def serialize_report(record: HealthReport) -> ReportDetail:
    try:
        return ReportDetail(
            id=record.id, patient_id=record.patient_id, report_type=record.report_type,
            title=record.title, created_at=utc_iso(record.created_at), **record.payload,
        )
    except (ValidationError, TypeError) as exc:
        raise HTTPException(409, "This saved report is incomplete. Generate a new report from the original records.") from exc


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


def saved_symptoms(source: SymptomSubmission) -> list[dict[str, Any]]:
    symptoms = source.symptoms or []
    if not symptoms:
        raise HTTPException(409, "This saved assessment contains no symptoms.")
    try:
        if not isinstance(symptoms, list):
            raise TypeError("Invalid saved symptom list")
        symptoms = [ValidatedSymptom.model_validate(item).model_dump(mode="json") for item in symptoms]
    except (ValidationError, TypeError) as exc:
        raise HTTPException(409, "This saved symptom check is incomplete. Run a new symptom check before reporting it.") from exc
    return symptoms


def create_disease_report(db: Session, actor: User, assessment_id: int) -> ReportDetail:
    source = db.get(SymptomSubmission, assessment_id)
    if source is None:
        raise HTTPException(404, "Symptom assessment not found.")
    patient = authorize_patient(db, actor, source.user_id)
    symptoms = saved_symptoms(source)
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
    context = deepcopy(source.input_context) if source.input_context is not None else {}
    if not isinstance(context, dict):
        raise HTTPException(409, "This saved risk record is incomplete. Run a new risk assessment before reporting it.")
    request = context.get("request_snapshot", {})
    factors = deepcopy(source.contributing_factors) if source.contributing_factors is not None else []
    if not isinstance(request, dict) or not isinstance(factors, list) or any(not isinstance(item, dict) for item in factors):
        raise HTTPException(409, "This saved risk record is incomplete. Run a new risk assessment before reporting it.")
    if request.get("vitals") is not None:
        try:
            VitalSignsInput.model_validate(request["vitals"])
        except ValidationError as exc:
            raise HTTPException(409, "The saved risk measurements are incomplete. Run a new risk assessment before reporting it.") from exc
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
        "recorded_status": source.status, "contributing_factors": factors,
        "input_context": context,
    }


def risk_report_sections(data: dict[str, Any]) -> list[dict]:
    risk = data["assessment"] or {}
    emergency = risk.get("emergency_assessment") or {}
    urgent_steps = (emergency.get("immediate_actions") or risk.get("preventive_next_steps") or []) if emergency.get("is_emergency") else []
    score = risk.get("composite_risk_score", data["recorded_score"])
    sections = [section("Care priority", [
        field("Recorded risk category", data["recorded_category"]),
        field("Composite risk score" if data["snapshot_complete"] else "Recorded score", f"{score}/100" if score is not None else None),
        field("Care priority", risk.get("care_priority")),
        field("Response window", risk.get("response_window")),
        field("Where to seek care", risk.get("recommended_care_setting")),
        field("Record completeness", "Full assessment snapshot" if data["snapshot_complete"] else "Legacy record: a full assessment was not saved. Missing details have not been reconstructed or estimated."),
    ])]
    if urgent_steps:
        sections[0]["fields"].insert(3, field("Recorded urgent next steps", "\n".join(urgent_steps)))
    if data["snapshot_complete"]:
        emergency = risk["emergency_assessment"]
        severity = risk["severity_evaluation"]
        calculation = risk["health_risk_calculation"]
        sections.extend([
            section("Emergency assessment", [
                field("Emergency flag at assessment", "Emergency identified" if emergency["is_emergency"] else "No emergency identified by the assessment"),
                field("Triage summary", emergency["triage_summary"]),
                field("Immediate actions", "\n".join(emergency["immediate_actions"] or urgent_steps) or "No immediate actions recorded"),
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
        sections.append(section("Saved contributing factors", [field(str(item.get("factor") or "Factor"), item.get("details", item.get("points"))) for item in data["contributing_factors"]]))
    vitals = data["input_context"].get("request_snapshot", {}).get("vitals") or {}
    if vitals:
        labels = {"heart_rate": "Heart rate (bpm)", "spo2": "Oxygen saturation (%)", "systolic_bp": "Systolic blood pressure (mmHg)", "diastolic_bp": "Diastolic blood pressure (mmHg)", "temperature": "Temperature (C)", "respiratory_rate": "Respiratory rate (breaths/min)"}
        sections.append(section("Measurements at assessment", [field(labels.get(key, key.replace("_", " ").title()), value) for key, value in vitals.items() if value is not None]))
    return sections


def list_report_sources(db: Session, actor: User, patient_id: int, kind: str,
                         limit: int, offset: int) -> list[ReportSourceItem]:
    authorize_patient(db, actor, patient_id)
    model = SymptomSubmission if kind == "symptom_assessment" else HealthRiskAssessment
    rows = db.scalars(select(model).where(model.user_id == patient_id)
                      .order_by(model.created_at.desc(), model.id.desc()).offset(offset).limit(limit)).all()
    result = []
    for row in rows:
        if kind == "symptom_assessment":
            items = row.symptoms if isinstance(row.symptoms, list) else []
            names = [str(item.get("name") or item.get("symptom_id") or "Unknown symptom") for item in items[:3] if isinstance(item, dict)]
            label = ", ".join(names) or "Saved symptom check"
        else:
            label = row.status.split(":", 1)[1].title() if row.status.startswith("categorized:") else "Partial risk record"
        result.append(ReportSourceItem(id=row.id, kind=kind, recorded_at=utc_iso(row.created_at), label=label))
    return result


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


def history_section(history: dict | None) -> dict:
    if history is None:
        return section("Health history", [field("Health history", "Not recorded")])
    medications = [" · ".join(str(item[key]) for key in ("name", "dosage", "frequency") if item.get(key)) for item in history.get("current_medications", [])]
    surgeries = [" · ".join(str(item[key]) for key in ("procedure", "year", "notes") if item.get(key)) for item in history.get("past_surgeries", [])]
    lifestyle = [f"{key.replace('_', ' ').title()}: {value}" for key, value in (history.get("lifestyle_factors") or {}).items() if value is not None]
    return section("Health history", [
        field("Blood group", history.get("blood_group")),
        field("Conditions", list_text(history.get("chronic_conditions"))),
        field("Allergies", list_text(history.get("allergies"))),
        field("Medicines", "\n".join(medications) or "None recorded"),
        field("Past procedures", "\n".join(surgeries) or "None recorded"),
        field("Family history", list_text(history.get("family_history"))),
        field("Daily habits", "\n".join(lifestyle) or "Not recorded"),
    ])


def create_patient_summary(db: Session, actor: User, patient_id: int) -> ReportDetail:
    patient = authorize_patient(db, actor, patient_id)
    history = db.scalar(select(MedicalHistory).where(MedicalHistory.user_id == patient_id))
    history_data = MedicalHistoryResponse.model_validate(history).model_dump(mode="json") if history else None
    checks = db.scalars(select(SymptomSubmission).where(SymptomSubmission.user_id == patient_id)
                        .order_by(SymptomSubmission.created_at.desc(), SymptomSubmission.id.desc()).limit(5)).all()
    risk = db.scalar(select(HealthRiskAssessment).where(HealthRiskAssessment.user_id == patient_id)
                     .order_by(HealthRiskAssessment.created_at.desc(), HealthRiskAssessment.id.desc()).limit(1))
    disease = db.scalar(select(HealthReport).where(HealthReport.patient_id == patient_id, HealthReport.report_type == "disease_prediction")
                        .order_by(HealthReport.created_at.desc(), HealthReport.id.desc()).limit(1))
    plan = db.scalar(select(RecommendationPlan).where(RecommendationPlan.user_id == patient_id)
                     .order_by(RecommendationPlan.created_at.desc(), RecommendationPlan.id.desc()).limit(1))
    counts = {key: db.scalar(select(func.count()).select_from(model).where(model.user_id == patient_id)) or 0
              for key, model in (("symptom_checks", SymptomSubmission), ("risk_assessments", HealthRiskAssessment), ("care_plans", RecommendationPlan))}
    risk_data = risk_record_data(risk) if risk else None
    sections = [section("Summary context", [
        field("Scope", "A snapshot of the available records at generation time. Sources may come from different checks; each source is dated."),
        *[field(key.replace("_", " ").title(), value) for key, value in counts.items()],
    ])]
    if risk:
        priority = risk_report_sections(risk_data)[0]
        priority["title"] = "Latest recorded care priority"
        priority["fields"].insert(0, field("Assessment recorded at", utc_iso(risk.created_at)))
        sections.append(priority)
    sections.append(history_section(history_data))
    sources = []
    if history:
        sources.append({"kind": "medical_history", "id": history.id, "recorded_at": utc_iso(history.updated_at), "note": "Health history as recorded when this summary was generated."})
    check_data = []
    for check in checks:
        sources.append({"kind": "symptom_assessment", "id": check.id, "recorded_at": utc_iso(check.created_at), "note": "Saved symptom check; up to five recent checks are included."})
        check_data.append({"id": check.id, "created_at": utc_iso(check.created_at), "symptoms": saved_symptoms(check), "correlation_summary": deepcopy(check.correlation_summary)})
    sections.append(section("Recent symptom checks", [field(f"Check #{item['id']} · {item['created_at']}", list_text([f"{symptom['name']} ({symptom['severity']}, {symptom['duration_days']} days)" for symptom in item["symptoms"]])) for item in check_data] or [field("Symptom checks", "Not recorded")]))
    disease_data = None
    if disease:
        try:
            saved = serialize_report(disease)
            prediction_snapshot = ComprehensivePredictionResponse.model_validate(saved.data.get("prediction")).model_dump(mode="json")
        except ValidationError as exc:
            raise HTTPException(409, "The latest saved disease prediction is incomplete. Generate a new disease prediction report before creating a summary.") from exc
        disease_data = {"report_id": disease.id, "created_at": utc_iso(disease.created_at), "prediction": prediction_snapshot}
        prediction = disease_data["prediction"]
        sections.append(section("Latest saved disease prediction report", [
            field("Possible condition", prediction["classification"]["display_name"]),
            field("Summary", prediction["clinical_summary"]),
            field("Symptom alignment", f"{prediction['confidence']['confidence_percent']}/100; not a disease probability"),
        ]))
        sources.append({"kind": "disease_prediction_report", "id": disease.id, "recorded_at": utc_iso(disease.created_at), "note": "Most recent saved disease report; it may concern a different check than the latest risk assessment."})
    else:
        sections.append(section("Latest saved disease prediction report", [field("Disease report", "Not recorded. Generate a disease prediction report from a saved symptom check to include it.")]))
    if risk:
        sources.append({"kind": "risk_assessment", "id": risk.id, "recorded_at": utc_iso(risk.created_at), "note": "Most recent saved risk assessment. It may concern a different check than the disease report."})
        sections.extend(risk_report_sections(risk_data)[1:])
    else:
        sections.append(section("Latest risk assessment", [field("Risk assessment", "Not recorded")]))
    plan_data = deepcopy(plan.plan_payload) if plan else None
    if plan:
        plan_data["plan_id"] = plan.id
        sources.append({"kind": "recommendation_plan", "id": plan.id, "recorded_at": utc_iso(plan.created_at), "note": "Most recent saved care plan; it may originate from another check."})
        healthcare = plan_data.get("healthcare", {})
        follow_up = plan_data.get("follow_up", {})
        sections.append(section("Latest saved care plan", [
            field("Condition context", plan.predicted_disease), field("Specialist", plan.recommended_specialist),
            field("Follow-up window", plan.follow_up_window), field("Care advice", "\n".join(healthcare.get("supportive_care_steps", [])) or "Not recorded"),
            field("Medicine and allergy cautions", "\n".join(f"{item['severity']}: {item['title']} — {item['detail']}" for item in healthcare.get("safety_precautions", [])) or "None recorded"),
            field("When to seek immediate care", "\n".join(follow_up.get("immediate_er_triggers", [])) or "Not recorded"),
        ]))
    else:
        sections.append(section("Latest saved care plan", [field("Care plan", "Not recorded")]))
    return save_report(db, actor, patient, "patient_summary", "Patient health summary", sources, sections, {
        "medical_history": history_data, "recent_symptom_checks": check_data,
        "latest_disease_report": disease_data, "latest_risk_assessment": risk_data,
        "latest_care_plan": plan_data, "record_counts": counts,
    })
