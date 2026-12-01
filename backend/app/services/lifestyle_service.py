"""Lifestyle Advice Service for Module 5 (Component 3).

Generates condition-aware dietary, hydration, sleep, physical activity, and
behavioral habit modification advice tailored to patient lifestyle factors and risk tier.
"""

from __future__ import annotations

from typing import Any

from app.data.disease_dataset import DISEASE_PROFILES
from app.data.treatment_knowledge import resolve_advisory_profile
from app.schemas.recommendations import (
    LifestyleAdviceResult,
    LifestylePillarItem,
    RecommendationRequest,
)


def _infer_category(disease_name: str | None) -> str | None:
    if not disease_name:
        return None
    for key, prof in DISEASE_PROFILES.items():
        if key.lower() == disease_name.strip().lower():
            return prof["category"]
    return None


def generate_lifestyle_advice(
    request: RecommendationRequest,
    medical_history: dict[str, Any] | None = None,
) -> LifestyleAdviceResult:
    """Produce tailored nutrition, rest, sleep, and habit-change recommendations."""
    effective_history = medical_history if medical_history is not None else (request.medical_history or {})
    inferred_cat = request.disease_category or _infer_category(request.predicted_disease)

    matched_profile, profile = resolve_advisory_profile(
        predicted_disease=request.predicted_disease,
        disease_category=inferred_cat,
    )

    nutrition = list(profile["nutrition_hydration"])
    activity = list(profile["activity_rest"])
    adjustments: list[LifestylePillarItem] = []
    avoid_list: list[str] = []

    lifestyle = effective_history.get("lifestyle_factors") or {}
    smoking = str(lifestyle.get("smoking_status") or "").lower()
    alcohol = str(lifestyle.get("alcohol_consumption") or "").lower()
    phys_act = str(lifestyle.get("physical_activity") or "").lower()
    sleep_hours = lifestyle.get("sleep_hours")

    risk_upper = request.risk_category.strip().title()
    if risk_upper in ("High", "Critical"):
        activity.insert(
            0,
            "Acute Recovery Priority: Suspend strenuous workouts and prioritize physical rest until acute symptoms stabilize.",
        )

    # Habit modification checks
    if smoking in ("current", "active", "yes", "daily"):
        adjustments.append(
            LifestylePillarItem(
                pillar="Habit Modification",
                recommendation="Enroll in a structured smoking cessation plan (nicotine replacement or behavioral support) and eliminate secondhand smoke exposure.",
                rationale="Tobacco smoke impairs mucociliary airway clearance, worsens vascular endothelial stress, and delays healing.",
            )
        )
        avoid_list.append("Cigarettes, vaping aerosols, and smoky indoor environments")

    if alcohol in ("heavy", "moderate", "frequent"):
        adjustments.append(
            LifestylePillarItem(
                pillar="Habit Modification",
                recommendation="Eliminate or strictly limit alcohol intake during illness recovery and medication therapy.",
                rationale="Alcohol promotes dehydration, impairs immune response, irritates gastric mucosa, and stresses hepatic metabolism.",
            )
        )
        avoid_list.append("Alcoholic beverages during recovery or concurrent medication use")

    if phys_act in ("sedentary", "low", "none") and risk_upper in ("Low", "Moderate"):
        adjustments.append(
            LifestylePillarItem(
                pillar="Physical Activity & Rest",
                recommendation="Incorporate 20–30 minutes of low-impact walking or gentle stretching on 5 days/week once acute symptoms ease.",
                rationale="Regular moderate movement improves insulin sensitivity, arterial blood pressure, and respiratory conditioning.",
            )
        )

    if isinstance(sleep_hours, (int, float)) and sleep_hours < 6.5:
        adjustments.append(
            LifestylePillarItem(
                pillar="Sleep Hygiene",
                recommendation=f"Gradually increase nightly sleep from {sleep_hours}h toward 7–8.5 hours with a screen-free wind-down routine 45 minutes before bed.",
                rationale="Chronic sleep deficit elevates inflammatory cytokines and lowers immune defense.",
            )
        )
    else:
        adjustments.append(
            LifestylePillarItem(
                pillar="Sleep Hygiene",
                recommendation="Maintain a consistent sleep-wake schedule (7–8 hours) in a dark, well-ventilated room.",
                rationale="Consistent restorative sleep accelerates tissue repair and autonomic recovery.",
            )
        )

    # Always include nutrition pillar summary
    adjustments.append(
        LifestylePillarItem(
            pillar="Nutrition & Hydration",
            recommendation=nutrition[0] if nutrition else "Consume nutrient-dense, minimally processed meals with steady water intake.",
            rationale=f"Tailored nutritional support for {matched_profile} metabolic and mucosal recovery.",
        )
    )

    # Disease-specific avoidances
    cat_lower = (inferred_cat or "").lower()
    if "gastro" in cat_lower or matched_profile in ("GERD", "Peptic Ulcer"):
        avoid_list.extend(["Very spicy, deep-fried, or acidic meals close to bedtime", "Excessive caffeine & carbonated drinks"])
    if "hepatic" in cat_lower:
        avoid_list.extend(["All alcohol", "Heavy fatty/oily meals & unregulated herbal remedies"])
    if "cardio" in cat_lower or matched_profile == "Hypertension":
        avoid_list.extend(["High-sodium processed foods, pickles, and canned broths"])
    if matched_profile == "Diabetes":
        avoid_list.extend(["Sugary sodas, fruit juices with added sugar, and ultra-refined pastries"])

    avoid_list = list(dict.fromkeys(avoid_list)) or ["Self-medication without guidance", "Excessive caffeine or sleep deprivation"]

    return LifestyleAdviceResult(
        matched_profile=matched_profile,
        nutrition_and_hydration=nutrition,
        activity_and_rest=activity,
        personalized_habit_adjustments=adjustments,
        things_to_avoid=avoid_list,
    )
