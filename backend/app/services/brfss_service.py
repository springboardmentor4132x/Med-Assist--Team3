"""Offline BRFSS reference data, kept separate from individual risk scoring."""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

REFERENCE_FILE = Path(__file__).resolve().parent.parent / "data" / "brfss" / "reference_2023.json"


@lru_cache(maxsize=1)
def load_brfss_reference() -> dict:
    reference = json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))
    if reference.get("year") != 2023 or len(reference.get("indicators", {})) != 6:
        raise ValueError("BRFSS reference schema is invalid")
    for indicator in reference["indicators"].values():
        if not 0 <= indicator["percent"] <= 100:
            raise ValueError("BRFSS reference percentage is out of bounds")
    return reference


def population_context(medical_history: dict) -> dict:
    """Return reference indicators relevant to saved lifestyle and conditions."""
    reference = deepcopy(load_brfss_reference())
    lifestyle = medical_history.get("lifestyle_factors") or {}
    conditions = " ".join(str(x).casefold() for x in medical_history.get("chronic_conditions", []))
    selected = []
    if lifestyle.get("smoking_status") == "current":
        selected.append("current_smoking")
    if lifestyle.get("physical_activity") == "sedentary":
        selected.append("physical_inactivity")
    if lifestyle.get("alcohol_consumption") == "heavy":
        selected.append("heavy_drinking")
    for keyword, key in [("diabet", "diabetes"), ("hypertension", "hypertension"), ("asthma", "current_asthma")]:
        if keyword in conditions:
            selected.append(key)
    reference["indicators"] = [{"id": key, **value} for key, value in reference["indicators"].items() if key in selected]
    return reference
