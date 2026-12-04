
from typing import Any

from app.services.brfss_service import population_context


def _unique_values(values: list[str]) -> list[str]:
    """Case-insensitive duplicates must not increase a patient's index."""
    return list(dict.fromkeys(str(value).strip().casefold() for value in values if str(value).strip()))


def calculate_health_risk(
    submission: dict[str, Any],
    medical_history: dict[str, Any] | None = None,
    disease_prediction: dict[str, Any] | None = None,
) -> dict[str, Any]:

    medical_history = medical_history or {}
    disease_prediction = disease_prediction or {}

    score = 0
    factors = []

    def add_factor(name: str, points: int, details: Any) -> None:
        nonlocal score
        score += points
        factors.append({
            "factor": name,
            "points": points,
            "details": details,
        })

    # Reported symptoms: capped contribution.
    symptoms = _unique_values(submission.get("symptoms", []))
    if symptoms:
        points = min(len(symptoms) * 5, 25)
        add_factor("Reported symptoms", points, symptoms)

    # Existing chronic conditions.
    conditions = _unique_values(medical_history.get("chronic_conditions", []) or [])
    if conditions:
        points = min(len(conditions) * 10, 30)
        add_factor("Chronic conditions", points, conditions)

    # Family history: capped contribution.
    family_history = _unique_values(medical_history.get("family_history", []) or [])
    if family_history:
        points = min(len(family_history) * 5, 15)
        add_factor("Family history", points, family_history)

    # Lifestyle indicators.
    lifestyle = medical_history.get("lifestyle_factors", {}) or {}
    lifestyle_points = 0

    if lifestyle.get("smoking_status") == "current":
        lifestyle_points += 10

    if lifestyle.get("alcohol_consumption") == "heavy":
        lifestyle_points += 5

    if lifestyle.get("physical_activity") == "sedentary":
        lifestyle_points += 5

    if lifestyle_points:
        add_factor(
            "Lifestyle factors",
            min(lifestyle_points, 20),
            lifestyle,
        )

    # Module 3 prediction is context only, not an added score.
    predicted_disease = disease_prediction.get("predicted_disease")
    if predicted_disease:
        factors.append({
            "factor": "Disease prediction context",
            "points": 0,
            "details": predicted_disease,
            "note": "Not independently validated as a risk factor.",
        })

    # Keep the result within the 0–100 range.
    score = min(score, 100)

    if score <= 30:
        category = "Low"
    elif score <= 60:
        category = "Moderate"
    elif score <= 80:
        category = "High"
    else:
        category = "Very High"

    return {
        "status": "provisional",
        "method": "educational_rule_index_v1",
        "clinical_validation": False,
        "risk_score": score,
        "risk_category": category,
        "contributing_factors": factors,
        "population_context": population_context(medical_history),
        "message": (
            "This is an experimental educational index based on "
            "selected reported factors. It is not a clinically "
            "validated risk prediction or medical diagnosis. "
            "Consult a qualified healthcare professional."
        ),
    }
