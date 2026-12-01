"""Severity Evaluation Service for Module 4 (Component 1).

Computes quantitative symptom severity scores using standardized clinical weights
from the Kaggle Symptom-severity dataset, patient-reported intensity, symptom
duration persistence, and organ-system burden aggregation.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from app.schemas.severity import (
    OrganSystemBurden,
    SeverityEvaluationRequest,
    SeverityEvaluationResponse,
    SeverityGrade,
    SeverityIntensity,
    SymptomSeverityDetail,
    SymptomSeverityInputItem,
)
from app.services.symptom_service import _clean_string, resolve_symptom

SEVERITY_CSV_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "kaggle" / "Symptom-severity.csv"
)

# Bridge clinical terms from the Module 2/3 vocabulary to Kaggle severity keys
SEVERITY_KEY_ALIASES: dict[str, str] = {
    "fever": "high_fever",
    "shortness_of_breath": "breathlessness",
    "dyspnea": "breathlessness",
    "difficulty_breathing": "breathlessness",
    "chest_tightness": "chest_pain",
    "cold_sweats": "sweating",
    "cold_sweat": "sweating",
    "radiating_arm_pain": "chest_pain",
    "polydipsia": "excessive_hunger",
    "unexplained_weight_loss": "weight_loss",
    "cough_with_sputum": "phlegm",
    "diarrhea": "diarrhoea",
    "burning_urination": "burning_micturition",
    "frequent_urination": "polyuria",
    "yellowing_of_skin": "yellowish_skin",
    "heartburn": "acidity",
    "acid_reflux": "acidity",
    "syncope": "coma",
    "fainting": "dizziness",
    "wheezing": "breathlessness",
    "runny_nose": "runny_nose",
}

INTENSITY_MULTIPLIERS: dict[SeverityIntensity, float] = {
    "mild": 1.0,
    "moderate": 1.35,
    "severe": 1.75,
}


@lru_cache(maxsize=1)
def load_kaggle_severity_weights() -> dict[str, int]:
    """Load standardized 1-7 clinical weights from Kaggle Symptom-severity.csv."""
    weights: dict[str, int] = {}
    if not SEVERITY_CSV_PATH.exists():
        return weights

    with SEVERITY_CSV_PATH.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            raw_sym = (row.get("Symptom") or "").strip()
            raw_weight = (row.get("weight") or "").strip()
            if not raw_sym or not raw_weight:
                continue
            cleaned = _clean_string(raw_sym)
            try:
                weight_val = max(1, min(7, int(float(raw_weight))))
            except ValueError:
                weight_val = 3
            weights[cleaned] = weight_val
    return weights


def _duration_multiplier(duration_days: int) -> float:
    """Apply progressive clinical persistence weighting based on duration."""
    if duration_days <= 2:
        return 1.0
    if duration_days <= 7:
        return 1.15
    if duration_days <= 21:
        return 1.3
    return 1.45


def _determine_severity_grade(score: float, red_flag_count: int, max_weight: int) -> SeverityGrade:
    """Classify numeric severity score and clinical flags into a severity grade."""
    if score >= 80.0 or (red_flag_count >= 2 and score >= 65.0):
        return "Critical"
    if score >= 60.0 or (red_flag_count >= 1 and max_weight >= 6 and score >= 50.0):
        return "Severe"
    if score >= 35.0:
        return "Moderate"
    if score >= 15.0:
        return "Mild"
    return "Minimal"


def evaluate_symptom_severity(request: SeverityEvaluationRequest) -> SeverityEvaluationResponse:
    """Evaluate quantitative severity and organ-system burden for submitted symptoms."""
    if not request.symptoms:
        raise ValueError("At least one symptom must be provided for severity evaluation.")

    kaggle_weights = load_kaggle_severity_weights()

    # Normalize mixed input items (str or structured object) and deduplicate
    intensity_rank: dict[SeverityIntensity, int] = {"mild": 1, "moderate": 2, "severe": 3}
    normalized_items: dict[str, SymptomSeverityInputItem] = {}

    for raw in request.symptoms:
        if isinstance(raw, str):
            item = SymptomSeverityInputItem(symptom_id=raw)
        else:
            item = raw

        meta = resolve_symptom(item.symptom_id)
        canon_id = meta.id if meta else _clean_string(item.symptom_id)
        canon_id = SEVERITY_KEY_ALIASES.get(canon_id, canon_id) if meta is None else meta.id

        if canon_id not in normalized_items:
            normalized_items[canon_id] = SymptomSeverityInputItem(
                symptom_id=canon_id,
                severity=item.severity,
                duration_days=item.duration_days,
            )
        else:
            prev = normalized_items[canon_id]
            best_sev = (
                item.severity
                if intensity_rank[item.severity] > intensity_rank[prev.severity]
                else prev.severity
            )
            normalized_items[canon_id] = SymptomSeverityInputItem(
                symptom_id=canon_id,
                severity=best_sev,
                duration_days=max(prev.duration_days, item.duration_days),
            )

    details: list[SymptomSeverityDetail] = []
    system_weights: dict[str, list[int]] = defaultdict(list)

    for canon_id, item in normalized_items.items():
        meta = resolve_symptom(canon_id)
        kaggle_key = SEVERITY_KEY_ALIASES.get(canon_id, canon_id)

        if meta:
            display_name = meta.name
            category = meta.category
            is_red_flag = meta.is_red_flag
            fallback_weight = meta.clinical_weight
        else:
            display_name = canon_id.replace("_", " ").title()
            category = "General"
            is_red_flag = False
            fallback_weight = 3

        # Prefer Kaggle clinical severity weight when present, else Module 2 catalog weight
        clinical_weight = kaggle_weights.get(
            kaggle_key, kaggle_weights.get(_clean_string(canon_id), fallback_weight)
        )
        clinical_weight = max(1, min(7, int(clinical_weight)))

        int_mult = INTENSITY_MULTIPLIERS[item.severity]
        dur_mult = _duration_multiplier(item.duration_days)
        weighted_score = round(clinical_weight * int_mult * dur_mult, 2)

        details.append(
            SymptomSeverityDetail(
                symptom_id=canon_id,
                display_name=display_name,
                system_category=category,
                reported_intensity=item.severity,
                duration_days=item.duration_days,
                clinical_weight=clinical_weight,
                intensity_multiplier=int_mult,
                duration_multiplier=dur_mult,
                weighted_severity_score=weighted_score,
                is_red_flag=is_red_flag,
            )
        )
        system_weights[category].append(clinical_weight)

    # Sort details from highest severity contribution to lowest
    details.sort(key=lambda d: d.weighted_severity_score, reverse=True)

    total_weight = sum(d.clinical_weight for d in details)
    max_weight = max(d.clinical_weight for d in details)
    avg_weight = round(total_weight / len(details), 2)
    red_flag_count = sum(1 for d in details if d.is_red_flag)

    # Compute normalized 0-100 overall severity score:
    # Peak symptom intensity (up to 45 pts) + Cumulative burden (up to 40 pts) + Red-flag premium (up to 15 pts)
    top_weighted = details[0].weighted_severity_score
    max_possible_single = 7.0 * 1.75 * 1.45  # 17.7625
    peak_component = min(45.0, (top_weighted / max_possible_single) * 45.0)

    total_weighted_sum = sum(d.weighted_severity_score for d in details)
    cumulative_component = min(40.0, (total_weighted_sum / 45.0) * 40.0)

    red_flag_component = min(15.0, red_flag_count * 7.5)
    overall_score = round(min(100.0, peak_component + cumulative_component + red_flag_component), 1)

    severity_grade = _determine_severity_grade(overall_score, red_flag_count, max_weight)

    # Build organ system burden breakdown
    burdens: list[OrganSystemBurden] = []
    for sys_name, w_list in system_weights.items():
        cum_w = sum(w_list)
        avg_w = round(cum_w / len(w_list), 2)
        if cum_w >= 14 or max(w_list) >= 7 and len(w_list) >= 2:
            b_level = "Critical"
        elif cum_w >= 9 or max(w_list) >= 6:
            b_level = "High"
        elif cum_w >= 5:
            b_level = "Moderate"
        else:
            b_level = "Low"
        burdens.append(
            OrganSystemBurden(
                system=sys_name,
                symptom_count=len(w_list),
                cumulative_weight=cum_w,
                average_weight=avg_w,
                burden_level=b_level,
            )
        )
    burdens.sort(key=lambda b: b.cumulative_weight, reverse=True)

    top_system = burdens[0].system if burdens else "General"
    summary = (
        f"Overall clinical severity evaluated as {severity_grade} ({overall_score}/100) across "
        f"{len(details)} symptom(s). Highest burden affects the {top_system} system"
        + (f" with {red_flag_count} red-flag indicator(s)." if red_flag_count else ".")
    )

    return SeverityEvaluationResponse(
        overall_severity_score=overall_score,
        severity_grade=severity_grade,
        total_symptoms_evaluated=len(details),
        total_clinical_weight=total_weight,
        max_symptom_weight=max_weight,
        average_symptom_weight=avg_weight,
        red_flag_count=red_flag_count,
        symptom_details=details,
        organ_system_burdens=burdens,
        severity_summary=summary,
        evaluated_at=datetime.now(timezone.utc).isoformat(),
    )
