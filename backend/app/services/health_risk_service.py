
from typing import Any


def calculate_health_risk(
    submission: dict[str, Any],
    medical_history: dict[str, Any] | None = None,
    disease_prediction: dict[str, Any] | None = None,
) -> dict[str, Any]:

    medical_history = medical_history or {}
    disease_prediction = disease_prediction or {}

    symptoms = submission.get("symptoms", [])
    factors = []

    if symptoms:
        factors.append({
            "factor": "Reported symptoms",
            "details": symptoms,
        })

    conditions = medical_history.get("chronic_conditions", [])
    if conditions:
        factors.append({
            "factor": "Chronic conditions",
            "details": conditions,
        })

    family_history = medical_history.get("family_history", [])
    if family_history:
        factors.append({
            "factor": "Family history",
            "details": family_history,
        })

    lifestyle = medical_history.get("lifestyle_factors", {})
    if lifestyle:
        factors.append({
            "factor": "Lifestyle factors",
            "details": lifestyle,
        })

    predicted_disease = disease_prediction.get("predicted_disease")

    if predicted_disease:
        factors.append({
            "factor": "Disease prediction context",
            "details": predicted_disease,
            "note": "Not independently validated as a risk factor.",
        })

    return {
        "status": "calculation_pending_validation",
        "risk_score": None,
        "contributing_factors": factors,
        "message": (
            "A validated scoring methodology is required "
            "before generating a numerical health risk score."
        ),
    }
