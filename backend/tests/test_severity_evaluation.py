"""Automated test suite for Module 4 (Component 1): Symptom Severity Evaluation."""

import pytest
from fastapi import HTTPException

from app.api.routes.severity import (
    evaluate_severity_endpoint,
    get_severity_weights_catalog,
)
from app.schemas.severity import (
    SeverityEvaluationRequest,
    SymptomSeverityInputItem,
)
from app.services.severity_service import (
    evaluate_symptom_severity,
    load_kaggle_severity_weights,
)


def test_load_kaggle_severity_weights_non_empty() -> None:
    weights = load_kaggle_severity_weights()
    assert len(weights) >= 100
    assert weights.get("chest_pain", 0) >= 1
    assert weights.get("high_fever", 0) >= 1


def test_evaluate_mild_short_duration_symptoms() -> None:
    req = SeverityEvaluationRequest(
        symptoms=[
            SymptomSeverityInputItem(symptom_id="fatigue", severity="mild", duration_days=1),
            SymptomSeverityInputItem(symptom_id="cough", severity="mild", duration_days=2),
        ]
    )
    res = evaluate_symptom_severity(req)
    assert res.total_symptoms_evaluated == 2
    assert res.severity_grade in ["Minimal", "Mild"]
    assert 0.0 <= res.overall_severity_score < 35.0
    assert res.red_flag_count == 0


def test_evaluate_severe_prolonged_multi_system_symptoms() -> None:
    req = SeverityEvaluationRequest(
        symptoms=[
            SymptomSeverityInputItem(symptom_id="chest_pain", severity="severe", duration_days=3),
            SymptomSeverityInputItem(symptom_id="breathlessness", severity="severe", duration_days=5),
            SymptomSeverityInputItem(symptom_id="high_fever", severity="severe", duration_days=10),
            SymptomSeverityInputItem(symptom_id="stomach_pain", severity="moderate", duration_days=14),
        ]
    )
    res = evaluate_symptom_severity(req)
    assert res.total_symptoms_evaluated == 4
    assert res.severity_grade in ["Severe", "Critical"]
    assert res.overall_severity_score >= 60.0
    assert res.red_flag_count >= 1
    assert len(res.organ_system_burdens) >= 2
    # Details must be sorted descending by weighted score
    scores = [d.weighted_severity_score for d in res.symptom_details]
    assert scores == sorted(scores, reverse=True)


def test_evaluate_deduplicates_preserving_worst_severity() -> None:
    req = SeverityEvaluationRequest(
        symptoms=[
            SymptomSeverityInputItem(symptom_id="fever", severity="mild", duration_days=1),
            SymptomSeverityInputItem(symptom_id="high_fever", severity="severe", duration_days=8),
        ]
    )
    res = evaluate_symptom_severity(req)
    assert res.total_symptoms_evaluated == 1
    detail = res.symptom_details[0]
    assert detail.reported_intensity == "severe"
    assert detail.duration_days == 8


def test_evaluate_accepts_plain_string_symptom_list() -> None:
    req = SeverityEvaluationRequest(symptoms=["shortness of breath", "headache", "chills"])
    res = evaluate_symptom_severity(req)
    assert res.total_symptoms_evaluated == 3
    assert res.overall_severity_score > 0.0


def test_route_handlers_and_validation() -> None:
    catalog = get_severity_weights_catalog()
    assert catalog["total_symptoms"] >= 100
    assert catalog["weight_scale"] == {"min": 1, "max": 7}

    req = SeverityEvaluationRequest(symptoms=["chest_pain", "high_fever"])
    res = evaluate_severity_endpoint(req)
    assert res.overall_severity_score > 0

    req.symptoms = []
    with pytest.raises(HTTPException) as exc_info:
        evaluate_severity_endpoint(req)
    assert exc_info.value.status_code == 422
