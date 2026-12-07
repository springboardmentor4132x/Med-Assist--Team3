"""Unified Risk Categorization Service for Module 4 (Component 4).

Integrates Severity Evaluation (Component 1), Health Risk Calculation (Component 2),
Emergency Case Identification (Component 3), and Module 3 Disease Urgency into
standardized clinical risk categories (Low / Moderate / High / Critical).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.health_risk_assessment import HealthRiskAssessment
from app.schemas.emergency import EmergencyAssessmentRequest
from app.schemas.risk_categorization import (
    RiskCategorizationRequest,
    RiskCategorizationResponse,
    RiskCategoryTier,
    RiskDomainBreakdown,
    SavedRiskAssessmentItem,
)
from app.schemas.severity import SeverityEvaluationRequest
from app.services.emergency_service import assess_patient_emergency
from app.services.health_risk_service import calculate_health_risk
from app.services.severity_service import evaluate_symptom_severity

DISEASE_URGENCY_SCORES: dict[str, float] = {
    "emergency": 95.0,
    "high": 72.0,
    "moderate": 42.0,
    "low": 15.0,
}


def categorize_patient_risk(
    request: RiskCategorizationRequest,
    medical_history: dict[str, Any] | None = None,
) -> RiskCategorizationResponse:
    """Execute full 4-component Module 4 clinical risk assessment and categorization."""
    effective_history = medical_history if medical_history is not None else (request.medical_history or {})
    disease_pred = request.disease_prediction or {}

    # 1. Component 1 — Severity Evaluation
    severity_req = SeverityEvaluationRequest(symptoms=request.symptoms)
    severity_res = evaluate_symptom_severity(severity_req)

    # Extract normalized symptom IDs for downstream components
    symptom_ids = [detail.symptom_id for detail in severity_res.symptom_details]

    # 2. Component 2 — Health Risk Calculation
    health_risk_res = calculate_health_risk(
        submission={"symptoms": symptom_ids},
        medical_history=effective_history,
        disease_prediction=disease_pred,
    )
    baseline_risk_score = float(health_risk_res.get("risk_score", 0.0))

    # 3. Component 3 — Emergency Case Identification
    known_conditions = [
        str(c) for c in (effective_history.get("chronic_conditions") or [])
    ]
    emergency_req = EmergencyAssessmentRequest(
        symptoms=symptom_ids,
        vitals=request.vitals,
        patient_age=request.patient_age,
        known_conditions=known_conditions,
    )
    emergency_res = assess_patient_emergency(emergency_req)

    # 4. Module 3 Diagnostic Prediction Context Score
    pred_urgency = str(disease_pred.get("urgency_level") or "low").lower()
    pred_name = str(disease_pred.get("predicted_disease") or "Unspecified")
    diagnostic_score = DISEASE_URGENCY_SCORES.get(pred_urgency, 15.0)

    # Weighted Composite Risk Calculation
    sev_weight_pct = 30
    hist_weight_pct = 25
    emerg_weight_pct = 30
    diag_weight_pct = 15

    sev_contrib = round(severity_res.overall_severity_score * (sev_weight_pct / 100.0), 1)
    hist_contrib = round(baseline_risk_score * (hist_weight_pct / 100.0), 1)
    emerg_contrib = round(emergency_res.risk_score * (emerg_weight_pct / 100.0), 1)
    diag_contrib = round(diagnostic_score * (diag_weight_pct / 100.0), 1)

    composite_score = round(
        min(100.0, sev_contrib + hist_contrib + emerg_contrib + diag_contrib), 1
    )

    # Safety-first clinical override & risk categorization rules
    escalation_triggered = False
    escalation_reason: str | None = None

    if emergency_res.is_emergency or emergency_res.urgency_tier == "CRITICAL_EMERGENCY":
        risk_category: RiskCategoryTier = "Critical"
        composite_score = max(composite_score, 85.0)
        escalation_triggered = True
        flag_titles = ", ".join(f.title for f in emergency_res.red_flags)
        escalation_reason = (
            f"Immediate emergency escalation triggered: {flag_titles}"
            if flag_titles
            else "Acute physiological emergency threshold exceeded."
        )
    elif (
        composite_score >= 65.0
        or severity_res.severity_grade in ("Severe", "Critical")
        or (pred_urgency == "high" and severity_res.overall_severity_score >= 50.0)
        or emergency_res.urgency_tier == "HIGH_URGENCY"
    ):
        risk_category = "High"
        composite_score = max(composite_score, 65.0)
        escalation_triggered = severity_res.severity_grade == "Critical"
        if escalation_triggered:
            escalation_reason = "Multiple high-severity red-flag symptoms detected."
    elif (
        composite_score >= 35.0
        or severity_res.severity_grade == "Moderate"
        or baseline_risk_score >= 31.0
    ):
        risk_category = "Moderate"
        composite_score = max(composite_score, 35.0)
    else:
        risk_category = "Low"

    # Clinical Priority & Next Steps Mapping
    if risk_category == "Critical":
        care_priority = "Immediate Emergency Intervention"
        response_window = "Immediate (< 15 minutes)"
        care_setting = emergency_res.recommended_destination
        next_steps = list(emergency_res.immediate_actions) or [
            "Call Emergency Services (112 / 911 / 108) immediately.",
            "Proceed directly to the nearest Hospital Emergency Department.",
        ]
    elif risk_category == "High":
        care_priority = "Urgent Same-Day Clinical Review"
        response_window = "Same Day (Within 4–6 Hours)"
        care_setting = "Urgent Care Clinic or Acute Outpatient Physician"
        next_steps = [
            "Schedule an urgent same-day evaluation with a physician or urgent care center.",
            "Monitor temperature, breathing comfort, and hydration every 2 hours.",
            "Seek immediate ER care if chest pain, breathlessness, or confusion develops.",
        ]
    elif risk_category == "Moderate":
        care_priority = "Timely Outpatient Consultation"
        response_window = "Within 24–48 Hours"
        care_setting = "Primary Care / General Physician Consultation"
        next_steps = [
            "Book an outpatient medical appointment within 24–48 hours.",
            "Track symptom progression and adhere to existing chronic condition medications.",
            "Escalate to urgent care if fever persists > 72 hours or symptoms intensify.",
        ]
    else:
        care_priority = "Routine Self-Care & Monitoring"
        response_window = "Routine / As Needed"
        care_setting = "Home Self-Care with Routine Primary Care Follow-up"
        next_steps = [
            "Rest, maintain adequate oral hydration, and monitor symptom duration.",
            "Re-evaluate symptoms if they persist beyond 5–7 days without improvement.",
        ]

    domain_breakdown = [
        RiskDomainBreakdown(
            domain="Symptom Severity Burden",
            raw_score=severity_res.overall_severity_score,
            weight_percent=sev_weight_pct,
            weighted_contribution=sev_contrib,
            status=severity_res.severity_grade,
            summary=severity_res.severity_summary,
        ),
        RiskDomainBreakdown(
            domain="Health History & Lifestyle",
            raw_score=baseline_risk_score,
            weight_percent=hist_weight_pct,
            weighted_contribution=hist_contrib,
            status=str(health_risk_res.get("risk_category", "Low")),
            summary=f"Evaluated {len(health_risk_res.get('contributing_factors', []))} clinical & lifestyle factor group(s).",
        ),
        RiskDomainBreakdown(
            domain="Acute Emergency & Vitals",
            raw_score=emergency_res.risk_score,
            weight_percent=emerg_weight_pct,
            weighted_contribution=emerg_contrib,
            status=emergency_res.urgency_tier,
            summary=emergency_res.triage_summary,
        ),
        RiskDomainBreakdown(
            domain="Disease Diagnostic Context",
            raw_score=diagnostic_score,
            weight_percent=diag_weight_pct,
            weighted_contribution=diag_contrib,
            status=pred_urgency.title(),
            summary=(
                f"Predicted condition '{pred_name}' carries {pred_urgency} clinical urgency."
                if disease_pred
                else "No Module 3 disease prediction context provided; defaulting to baseline."
            ),
        ),
    ]

    summary = (
        f"Categorized as {risk_category} Risk (Composite Score: {composite_score}/100). "
        f"Care Priority: {care_priority} ({response_window}). Recommended Setting: {care_setting}."
    )

    return RiskCategorizationResponse(
        risk_category=risk_category,
        composite_risk_score=composite_score,
        care_priority=care_priority,
        response_window=response_window,
        recommended_care_setting=care_setting,
        escalation_triggered=escalation_triggered,
        escalation_reason=escalation_reason,
        severity_evaluation=severity_res,
        health_risk_calculation=health_risk_res,
        emergency_assessment=emergency_res,
        domain_breakdown=domain_breakdown,
        preventive_next_steps=next_steps,
        categorization_summary=summary,
        assessed_at=datetime.now(timezone.utc).isoformat(),
    )


def save_categorized_assessment(
    db: Session,
    user_id: int,
    request: RiskCategorizationRequest,
    response: RiskCategorizationResponse,
    medical_history: dict[str, Any],
) -> int:
    """Persist unified risk categorization snapshot into health_risk_assessments."""
    symptom_ids = [d.symptom_id for d in response.severity_evaluation.symptom_details]
    factors = list(response.health_risk_calculation.get("contributing_factors", []))
    factors.append(
        {
            "factor": "Unified Risk Categorization",
            "points": int(round(response.composite_risk_score)),
            "details": {
                "risk_category": response.risk_category,
                "severity_grade": response.severity_evaluation.severity_grade,
                "emergency_tier": response.emergency_assessment.urgency_tier,
            },
        }
    )

    record = HealthRiskAssessment(
        user_id=user_id,
        risk_score=int(round(response.composite_risk_score)),
        status=f"categorized:{response.risk_category.lower()}",
        contributing_factors=factors,
        input_context={
            "symptoms": symptom_ids,
            "medical_history": medical_history,
            "disease_prediction": request.disease_prediction or {},
            "risk_category": response.risk_category,
            "risk_method": response.health_risk_calculation.get("method"),
            "brfss_reference_sha256": response.health_risk_calculation.get("population_context", {}).get("source_sha256"),
            "assessment_snapshot": response.model_dump(mode="json"),
            "request_snapshot": request.model_dump(mode="json"),
        },
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record.id


def _derive_category_from_record(rec: HealthRiskAssessment) -> str:
    if rec.status.startswith("categorized:"):
        return rec.status.split(":", 1)[1].title()
    score = rec.risk_score or 0
    if score >= 85:
        return "Critical"
    if score >= 65:
        return "High"
    if score >= 35:
        return "Moderate"
    return "Low"


def list_user_risk_assessments(db: Session, user_id: int) -> list[SavedRiskAssessmentItem]:
    """Fetch saved risk assessment history for a specific user."""
    records = db.scalars(
        select(HealthRiskAssessment)
        .where(HealthRiskAssessment.user_id == user_id)
        .order_by(desc(HealthRiskAssessment.created_at), desc(HealthRiskAssessment.id))
        .limit(20)
    ).all()

    return [
        SavedRiskAssessmentItem(
            id=r.id,
            user_id=r.user_id,
            risk_score=r.risk_score,
            risk_category=_derive_category_from_record(r),
            status=r.status,
            contributing_factors=r.contributing_factors or [],
            created_at=r.created_at.isoformat(),
        )
        for r in records
    ]
