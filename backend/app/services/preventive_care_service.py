"""Preventive Care Suggestions Service for Module 5 (Component 2).

Generates condition-specific and history-aware primary/secondary preventive care,
periodic lab screening schedules, immunization reminders, and contagion/hygiene measures.
"""

from __future__ import annotations

from typing import Any

from app.data.disease_dataset import DISEASE_PROFILES
from app.data.treatment_knowledge import resolve_advisory_profile
from app.schemas.recommendations import PreventiveCareResult, RecommendationRequest


def _infer_category(disease_name: str | None) -> str | None:
    if not disease_name:
        return None
    for key, prof in DISEASE_PROFILES.items():
        if key.lower() == disease_name.strip().lower():
            return prof["category"]
    return None


def generate_preventive_care_suggestions(
    request: RecommendationRequest,
    medical_history: dict[str, Any] | None = None,
) -> PreventiveCareResult:
    """Produce personalized preventive care, screenings, vaccinations, and hygiene measures."""
    effective_history = medical_history if medical_history is not None else (request.medical_history or {})
    inferred_cat = request.disease_category or _infer_category(request.predicted_disease)

    matched_profile, profile = resolve_advisory_profile(
        predicted_disease=request.predicted_disease,
        disease_category=inferred_cat,
    )

    preventive_measures = list(profile["preventive_care"])
    screenings = list(profile["screenings"])
    vaccinations = list(profile["vaccinations"])
    hygiene_precautions: list[str] = []

    # Family history preventive prompts
    family_history = [str(f).lower() for f in (effective_history.get("family_history") or [])]
    if any("diabetes" in f for f in family_history):
        screenings.append("Baseline Fasting Blood Glucose & HbA1c screening (elevated familial risk)")
    if any("heart" in f or "hypertension" in f or "cardiac" in f for f in family_history):
        screenings.append("Periodic Fasting Lipid Panel & Blood Pressure check (familial cardiovascular risk)")

    # Age-aware preventive prompts
    if request.patient_age is not None:
        if request.patient_age >= 60:
            vaccinations.append("Age 60+ Advisory: High-dose Influenza, RSV, and Shingles (Herpes Zoster) evaluation")
            screenings.append("Annual Renal Function (eGFR) and Bone Mineral Density evaluation as indicated")
        elif request.patient_age >= 45:
            screenings.append("Routine Colorectal & Lipid Cardiometabolic screening per primary care schedule")

    # Contagion & hygiene precautions if infectious, respiratory, or febrile
    norm_symptoms = {s.strip().lower().replace(" ", "_") for s in request.symptoms}
    cat_lower = (inferred_cat or "").lower()
    is_infectious_or_resp = (
        "infectious" in cat_lower
        or "respiratory" in cat_lower
        or bool({"high_fever", "fever", "cough", "sneezing", "diarrhoea", "diarrhea", "skin_rash"} & norm_symptoms)
    )

    if is_infectious_or_resp:
        hygiene_precautions.extend(
            [
                "Wash hands thoroughly with soap and water for 20+ seconds before meals and after coughing/sneezing.",
                "Avoid sharing utensils, towels, or close unmasked contact until fever-free for at least 24 hours without antipyretics.",
                "Ensure living areas and bedrooms have continuous fresh-air cross-ventilation.",
            ]
        )
    else:
        hygiene_precautions.extend(
            [
                "Maintain regular hand hygiene and safe, clean food and drinking water preparation.",
                "Keep immunization records accessible and updated during clinical visits.",
            ]
        )

    # Deduplicate while preserving order
    screenings = list(dict.fromkeys(screenings))
    vaccinations = list(dict.fromkeys(vaccinations))

    return PreventiveCareResult(
        matched_profile=matched_profile,
        preventive_measures=preventive_measures,
        recommended_screenings=screenings,
        vaccination_reminders=vaccinations,
        contagion_and_hygiene_precautions=hygiene_precautions,
    )
