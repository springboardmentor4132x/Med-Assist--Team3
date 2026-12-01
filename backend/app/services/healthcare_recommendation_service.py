"""Healthcare Recommendations Service for Module 5 (Component 1).

Generates evidence-aligned clinical healthcare recommendations, specialist
referrals, symptom-targeted comfort guidance, and personalized safety checks
cross-referenced against the patient's allergies, chronic conditions, and medications.
"""

from __future__ import annotations

from typing import Any

from app.data.disease_dataset import DISEASE_PROFILES
from app.data.treatment_knowledge import resolve_advisory_profile
from app.schemas.recommendations import (
    HealthcareRecommendationResult,
    RecommendationRequest,
    SafetyPrecautionItem,
)

CLINICAL_DISCLAIMER = (
    "Clinical Decision Support Notice: These preliminary healthcare and lifestyle recommendations "
    "are educational insights generated from reported symptoms and medical history. They do NOT "
    "constitute a prescription or definitive medical diagnosis. Always consult a licensed physician "
    "before starting, modifying, or stopping any medication or treatment."
)


def _infer_category_from_disease(disease_name: str | None) -> str | None:
    if not disease_name:
        return None
    for k, prof in DISEASE_PROFILES.items():
        if k.lower() == disease_name.strip().lower():
            return prof["category"]
    return None


def _build_safety_precautions(
    request: RecommendationRequest,
    contraindication_notes: list[str],
    medical_history: dict[str, Any],
) -> list[SafetyPrecautionItem]:
    """Screen patient's medical history (allergies, chronic conditions, medications) for safety warnings."""
    precautions: list[SafetyPrecautionItem] = []

    allergies = [str(a).strip() for a in (medical_history.get("allergies") or []) if str(a).strip()]
    conditions = [str(c).strip() for c in (medical_history.get("chronic_conditions") or []) if str(c).strip()]
    medications = medical_history.get("current_medications") or []

    # Allergy safety screening
    if allergies:
        allergy_str = ", ".join(allergies)
        precautions.append(
            SafetyPrecautionItem(
                severity="CRITICAL",
                title=f"Documented Allergy Alert ({allergy_str})",
                detail=(
                    f"Ensure prescribing clinicians and pharmacists verify avoidance of '{allergy_str}' "
                    "and structurally cross-reactive compounds before administering any medication."
                ),
                source_context="Patient Allergy History",
            )
        )

    # Condition-drug interaction alerts
    lower_conds = {c.lower().replace(" ", "_") for c in conditions}
    disease_lower = (request.predicted_disease or "").lower()

    if any(k in lower_conds for k in ["hypertension", "high_blood_pressure"]) or "hypertension" in disease_lower:
        precautions.append(
            SafetyPrecautionItem(
                severity="CAUTION",
                title="Blood Pressure & Decongestant Precaution",
                detail=(
                    "Avoid OTC oral decongestants (pseudoephedrine, phenylephrine) and minimize NSAID use, "
                    "as both can elevate arterial blood pressure and attenuate antihypertensive drugs."
                ),
                source_context="Hypertension / Cardiovascular History",
            )
        )

    if any(k in lower_conds for k in ["peptic_ulcer", "gastritis", "gerd", "kidney_disease", "ckd"]):
        precautions.append(
            SafetyPrecautionItem(
                severity="CAUTION",
                title="Gastric & Renal NSAID Precaution",
                detail=(
                    "Avoid self-medicating with ibuprofen, naproxen, or aspirin due to gastrointestinal bleeding "
                    "and renal perfusion risks. Confirm safer analgesic alternatives with your physician."
                ),
                source_context="Chronic Gastric / Renal Profile",
            )
        )

    if any(k in lower_conds for k in ["asthma", "bronchial_asthma"]) or "asthma" in disease_lower:
        precautions.append(
            SafetyPrecautionItem(
                severity="CAUTION",
                title="Airway Sensitivity & Beta-Blocker Warning",
                detail=(
                    "Verify any newly prescribed blood pressure or eye medications do not contain non-selective "
                    "beta-blockers, which can provoke bronchospasm."
                ),
                source_context="Respiratory / Asthma History",
            )
        )

    if medications:
        med_names = [
            m.get("name", str(m)) if isinstance(m, dict) else str(m)
            for m in medications
        ]
        precautions.append(
            SafetyPrecautionItem(
                severity="INFO",
                title="Active Medication Reconciliation Required",
                detail=(
                    f"Share active medications ({', '.join(med_names[:5])}) with your clinician before adding "
                    "new OTC remedies or prescriptions to screen for CYP450/metabolic drug interactions."
                ),
                source_context="Current Medications",
            )
        )

    for note in contraindication_notes:
        precautions.append(
            SafetyPrecautionItem(
                severity="CAUTION",
                title="Condition-Specific Safety Note",
                detail=note,
                source_context=request.predicted_disease or "Clinical Protocol",
            )
        )

    return precautions


def _symptom_comfort_measures(symptoms: list[str]) -> list[str]:
    """Generate targeted supportive relief tailored to actively reported symptoms."""
    norm = {s.strip().lower().replace(" ", "_") for s in symptoms}
    measures: list[str] = []

    if {"high_fever", "fever", "mild_fever", "chills"} & norm:
        measures.append("Fever management: Keep ambient room comfortable, wear breathable cotton layers, and hydrate regularly; use physician-advised antipyretics rather than alcohol rubs.")
    if {"cough", "phlegm", "cough_with_sputum", "sore_throat", "throat_irritation"} & norm:
        measures.append("Throat & airway soothing: Sip warm water, caffeine-free herbal tea, or warm saltwater gargles (for adults) and use cool-mist humidification.")
    if {"nausea", "vomiting", "diarrhoea", "diarrhea", "dehydration"} & norm:
        measures.append("Rehydration protocol: Take small, frequent sips (every 5–10 minutes) of Oral Rehydration Solution (ORS) to restore sodium, potassium, and fluids safely.")
    if {"headache", "throbbing_headache", "photophobia"} & norm:
        measures.append("Headache relief: Reduce bright screen exposure, rest in a quiet room, and maintain steady hydration.")
    if {"joint_pain", "muscle_pain", "back_pain", "joint_stiffness"} & norm:
        measures.append("Musculoskeletal comfort: Gentle joint elevation and targeted warm/cool packs for 15-minute intervals as tolerated.")

    if not measures:
        measures.append("Maintain adequate oral hydration, comfortable rest, and monitor for any new symptom onset.")

    return measures


def generate_healthcare_recommendations(
    request: RecommendationRequest,
    medical_history: dict[str, Any] | None = None,
) -> HealthcareRecommendationResult:
    """Produce Component 1 clinical healthcare recommendations & safety guidance."""
    effective_history = medical_history if medical_history is not None else (request.medical_history or {})
    inferred_cat = request.disease_category or _infer_category_from_disease(request.predicted_disease)

    matched_profile, profile = resolve_advisory_profile(
        predicted_disease=request.predicted_disease,
        disease_category=inferred_cat,
    )

    risk_upper = request.risk_category.strip().title()
    if risk_upper == "Critical":
        urgency_banner = (
            "CRITICAL EMERGENCY PRIORITY: Do not delay for routine outpatient advice — seek immediate "
            "Emergency Department care or activate emergency medical dispatch (112 / 911 / 108)."
        )
    elif risk_upper == "High":
        urgency_banner = (
            f"HIGH CLINICAL URGENCY: Arrange same-day urgent evaluation with a {profile['specialist']} "
            "or urgent care center."
        )
    elif risk_upper == "Moderate":
        urgency_banner = (
            f"MODERATE PRIORITY: Schedule a clinical consultation with a {profile['specialist']} "
            "within 24–48 hours for confirmatory evaluation."
        )
    else:
        urgency_banner = (
            f"ROUTINE CARE GUIDANCE: Manage with supportive self-care and consult a {profile['specialist']} "
            "if symptoms fail to resolve."
        )

    precautions = _build_safety_precautions(
        request=request,
        contraindication_notes=profile["contraindication_notes"],
        medical_history=effective_history,
    )
    symptom_relief = _symptom_comfort_measures(request.symptoms)

    return HealthcareRecommendationResult(
        matched_profile=matched_profile,
        recommended_specialist=profile["specialist"],
        secondary_specialists=profile["secondary_specialists"],
        urgency_banner=urgency_banner,
        supportive_care_steps=list(profile["supportive_care"]),
        symptom_targeted_relief=symptom_relief,
        safety_precautions=precautions,
        clinical_disclaimer=CLINICAL_DISCLAIMER,
    )
