"""Artifact-backed disease scoring for the educational symptom benchmark."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import sklearn

from app.data.disease_dataset import DISEASE_PROFILES, DiseaseProfile
from app.services.symptom_service import resolve_symptom

ARTIFACTS_DIR = Path(__file__).resolve().parent.parent / "ml" / "artifacts"
MODEL_FILE = ARTIFACTS_DIR / "disease_model.joblib"
FEATURES_FILE = ARTIFACTS_DIR / "feature_names.joblib"

KAGGLE_SYMPTOM_ALIASES = {
    "wheezing": "breathlessness", "shortness_of_breath": "breathlessness",
    "chest_tightness": "chest_pain", "cold_sweats": "sweating", "cold_sweat": "sweating",
    "radiating_arm_pain": "chest_pain", "fever": "high_fever",
    "unexplained_weight_loss": "weight_loss", "unexplained_weight_gain": "weight_gain",
    "increased_appetite": "excessive_hunger", "cough_with_sputum": "phlegm", "chronic_cough": "cough",
    "diarrhea": "diarrhoea", "burning_urination": "burning_micturition", "frequent_urination": "polyuria",
    "joint_stiffness": "movement_stiffness", "limited_joint_movement": "movement_stiffness",
    "yellowing_of_skin": "yellowish_skin", "acid_reflux": "acidity", "heartburn": "acidity",
    "throbbing_headache": "headache", "photophobia": "blurred_and_distorted_vision",
    "visual_aura": "visual_disturbances", "tachycardia": "palpitations", "pelvic_pain": "bladder_discomfort",
    "sneezing": "continuous_sneezing", "nasal_congestion": "congestion",
    "sore_throat": "throat_irritation", "watery_eyes": "watering_from_eyes",
    "blurred_vision": "blurred_and_distorted_vision", "night_sweats": "sweating", "low_grade_fever": "mild_fever",
    "spotting__urination": "spotting_urination", "foul_smell_of_urine": "foul_smell_of_urine",
    "dischromic__patches": "dischromic_patches",
}


def get_disease_profile(d_name: str) -> DiseaseProfile | None:
    return next((profile for name, profile in DISEASE_PROFILES.items() if name.casefold() == d_name.strip().casefold()), None)


class PredictionModelUnavailable(RuntimeError):
    """A missing, stale or inconsistent model must not silently train synthetic data."""


@dataclass
class DiseaseClassificationResult:
    predicted_disease: str
    display_name: str
    category: str
    icd10: str
    urgency_level: str
    description: str
    matched_symptoms: list[str]
    primary_symptoms_matched: list[str]
    total_symptoms_evaluated: int
    match_ratio: float

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["match_ratio"] = round(self.match_ratio, 4)
        return result


class DiseaseMLClassifier:
    _instance: DiseaseMLClassifier | None = None

    def __init__(self, artifacts_dir: Path = ARTIFACTS_DIR) -> None:
        try:
            self.metadata = json.loads((artifacts_dir / "model_metadata.json").read_text(encoding="utf-8"))
            if self.metadata.get("schema_version") != 2:
                raise ValueError("Model needs the current evaluation protocol")
            if self.metadata.get("sklearn_version") != sklearn.__version__:
                raise ValueError("Model and installed scikit-learn versions differ")
            for filename in ("disease_model.joblib", "feature_names.joblib"):
                expected = self.metadata["artifact_sha256"][filename]
                if hashlib.sha256((artifacts_dir / filename).read_bytes()).hexdigest() != expected:
                    raise ValueError("Model artifact checksum mismatch")
            self.model = joblib.load(artifacts_dir / "disease_model.joblib")
            self.feature_names = joblib.load(artifacts_dir / "feature_names.joblib")
            self.classes = list(map(str, self.model.classes_))
            if len(self.feature_names) != self.model.n_features_in_ or len(set(self.feature_names)) != len(self.feature_names):
                raise ValueError("Model feature schema mismatch")
            if self.classes != self.metadata["classes"]:
                raise ValueError("Model disease schema mismatch")
            for name in self.classes:
                profile = get_disease_profile(name)
                if not profile or not profile["primary_symptoms"] or not profile["category"] or profile["icd10"] == "R69":
                    raise ValueError(f"Missing disease metadata: {name}")
        except Exception as exc:
            raise PredictionModelUnavailable(
                "The prediction model is unavailable. Rebuild the verified dataset and model before retrying."
            ) from exc
        self.symptom_to_idx = {name: index for index, name in enumerate(self.feature_names)}

    @classmethod
    def get_instance(cls) -> DiseaseMLClassifier:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def normalize_symptom(self, symptom_id: str) -> str:
        cleaned = symptom_id.strip().lower().replace(" ", "_").replace("-", "_")
        if cleaned in KAGGLE_SYMPTOM_ALIASES:
            return KAGGLE_SYMPTOM_ALIASES[cleaned]
        meta = resolve_symptom(symptom_id)
        target = meta.id.lower() if meta else cleaned
        return KAGGLE_SYMPTOM_ALIASES.get(target, target)

    def normalize_symptoms(self, symptoms: list[str]) -> list[str]:
        return list(dict.fromkeys(self.normalize_symptom(s) for s in symptoms))

    def encode_symptoms(self, symptoms: list[str]) -> np.ndarray:
        vector = np.zeros(len(self.feature_names), dtype=np.float32)
        for symptom in self.normalize_symptoms(symptoms):
            if symptom in self.symptom_to_idx:
                vector[self.symptom_to_idx[symptom]] = 1.0
        return vector

    def _candidate(self, name: str, probability: float, symptoms: list[str]) -> dict[str, Any]:
        profile = get_disease_profile(name)
        if not profile:
            raise PredictionModelUnavailable("Disease metadata is unavailable for this model.")
        primary = set(self.normalize_symptoms(profile["primary_symptoms"]))
        known = primary | set(self.normalize_symptoms(profile["secondary_symptoms"]))
        probability = round(float(probability), 4)
        return {
            "disease": name, "display_name": profile["name"], "category": profile["category"],
            "icd10": profile["icd10"], "urgency_level": profile["urgency_level"],
            "probability": probability, "probability_percent": round(probability * 100, 2),
            "matched_symptoms": [s for s in symptoms if s in known],
            "primary_symptoms_matched": [s for s in symptoms if s in primary],
        }

    def predict_probabilities(self, symptoms: list[str], top_n: int = 5) -> dict[str, Any]:
        if not symptoms:
            raise ValueError("At least one symptom must be provided.")
        normalized = self.normalize_symptoms(symptoms)
        vector = self.encode_symptoms(normalized)
        if not np.any(vector):
            fallback = {
                "disease": "Undetermined Non-Specific Presentation", "display_name": "Undetermined / Non-Specific Clinical Presentation",
                "category": "General", "icd10": "R69", "urgency_level": "low",
                "probability": 0.0, "probability_percent": 0.0,
                "matched_symptoms": [], "primary_symptoms_matched": [],
            }
            candidates = [fallback]
        else:
            probabilities = self.model.predict_proba(vector.reshape(1, -1))[0]
            ranked = np.argsort(probabilities)[::-1][:max(1, min(top_n, len(self.classes)))]
            candidates = [self._candidate(self.classes[i], probabilities[i], normalized) for i in ranked]
        return {
            "top_prediction": candidates[0], "probabilities": candidates,
            "total_conditions_evaluated": len(self.classes), "evaluated_symptoms": normalized,
            "dominant_category": candidates[0]["category"],
        }

    def classify(self, symptoms: list[str]) -> DiseaseClassificationResult:
        result = self.predict_probabilities(symptoms, top_n=1)
        top = result["top_prediction"]
        profile = get_disease_profile(top["disease"])
        count = len(result["evaluated_symptoms"])
        return DiseaseClassificationResult(
            predicted_disease=top["disease"], display_name=top["display_name"], category=top["category"],
            icd10=top["icd10"], urgency_level=top["urgency_level"],
            description=profile["description"] if profile else "No reported symptoms map to the benchmark.",
            matched_symptoms=top["matched_symptoms"], primary_symptoms_matched=top["primary_symptoms_matched"],
            total_symptoms_evaluated=count, match_ratio=len(top["matched_symptoms"]) / max(1, count),
        )


def classify_patient_symptoms(symptoms: list[str]) -> DiseaseClassificationResult:
    return DiseaseMLClassifier.get_instance().classify(symptoms)


def predict_disease_probabilities(symptoms: list[str], top_n: int = 5) -> dict[str, Any]:
    return DiseaseMLClassifier.get_instance().predict_probabilities(symptoms, top_n=top_n)


DIAGNOSTIC_TESTS_MAP: dict[str, list[str]] = {
    "Diabetes": [
        "Fasting Plasma Glucose (FPG)",
        "HbA1c Glycated Hemoglobin Test",
        "Oral Glucose Tolerance Test (OGTT)",
        "Urinalysis for Microalbumin & Ketones",
    ],
    "Hypertension": [
        "24-Hour Ambulatory Blood Pressure Monitoring (ABPM)",
        "12-Lead Electrocardiogram (ECG)",
        "Basic Metabolic Panel (Electrolytes, Creatinine, eGFR)",
    ],
    "Bronchial Asthma": [
        "Spirometry Pre- and Post-Bronchodilator",
        "Fractional Exhaled Nitric Oxide (FeNO)",
        "Peak Expiratory Flow (PEF) Monitoring",
        "Allergy Skin Prick Testing",
    ],
    "Pneumonia": [
        "Chest Radiograph (CXR)",
        "Complete Blood Count (CBC) with Differential",
        "Sputum Gram Stain and Culture",
        "Pulse Oximetry",
    ],
    "Malaria": [
        "Thick and Thin Blood Smears",
        "Rapid Diagnostic Test (RDT) for Plasmodium",
        "Complete Blood Count (CBC)",
    ],
    "Dengue": [
        "Dengue NS1 Antigen ELISA",
        "Dengue IgM/IgG Serology",
        "Serial Platelet Count and Hematocrit",
    ],
    "Typhoid": [
        "Blood Culture for Salmonella Typhi",
        "Widal Agglutination Serology",
        "TyphiDot IgM Test",
        "Stool Culture",
    ],
    "Tuberculosis": [
        "GeneXpert MTB/RIF Assay",
        "Acid-Fast Bacilli (AFB) Sputum Smear Microscopy",
        "Chest X-Ray (Posterior-Anterior)",
        "Interferon-Gamma Release Assay (IGRA)",
    ],
    "Common Cold": [
        "Clinical Upper Airway Examination",
        "Rapid Multiplex Viral Swab (if atypical or severe)",
    ],
    "GERD": [
        "Upper Gastrointestinal Endoscopy (EGD)",
        "24-Hour Ambulatory Esophageal pH/Impedance Study",
    ],
    "Peptic Ulcer": [
        "Helicobacter pylori Stool Antigen or Urea Breath Test",
        "Upper GI Endoscopy with Biopsy",
        "Complete Blood Count for Anemia",
    ],
    "Gastroenteritis": [
        "Stool Microscopy and Enteric Culture",
        "Serum Electrolytes and Renal Function Panel",
        "Stool Multiplex PCR Panel",
    ],
    "Migraine": [
        "Comprehensive Neurological Examination",
        "Brain MRI/CT (if atypical or red-flag signs)",
    ],
    "Heart Attack": [
        "12-Lead Serial Electrocardiogram (ECG)",
        "High-Sensitivity Cardiac Troponin I/T",
        "Emergency Transthoracic Echocardiogram (TTE)",
        "Urgent Coronary Angiography",
    ],
    "Jaundice": [
        "Fractionated Serum Bilirubin (Total, Direct, Indirect)",
        "Liver Enzyme Panel (ALT, AST, ALP, GGT)",
        "Abdominal Ultrasonography",
    ],
    "Hepatitis": [
        "Viral Hepatitis Serology Panel (Anti-HAV IgM, HBsAg, Anti-HCV)",
        "Liver Function Tests (LFTs)",
        "Abdominal Ultrasound",
    ],
    "Urinary Tract Infection": [
        "Urinalysis (Leukocyte Esterase, Nitrites, Microscopic)",
        "Urine Culture and Antibiotic Sensitivity",
        "Renal Ultrasound (if recurrent or febrile)",
    ],
    "Arthritis": [
        "Rheumatoid Factor (RF) and Anti-CCP Antibodies",
        "ESR and C-Reactive Protein (CRP) Inflammatory Markers",
        "Plain Radiography of Affected Joints",
    ],
    "Allergy": [
        "Specific IgE Blood Test (ImmunoCAP)",
        "Skin Prick Testing",
        "Total Serum IgE Level",
    ],
    "COVID-19": [
        "SARS-CoV-2 RT-PCR Nasopharyngeal Swab",
        "Rapid Antigen Detection Test (RADT)",
        "Resting and Exertional Pulse Oximetry",
    ],
    "Hypothyroidism": [
        "Serum Thyroid Stimulating Hormone (TSH)",
        "Free Thyroxine (Free T4)",
        "Anti-Thyroid Peroxidase (Anti-TPO) Antibodies",
    ],
    "Hyperthyroidism": [
        "Serum Thyroid Stimulating Hormone (TSH)",
        "Free T3 and Free T4",
        "TSH Receptor Antibodies (TRAb)",
        "Radioactive Iodine Uptake (RAIU) Scan",
    ],
}

DIAGNOSTIC_TESTS_MAP["Heart attack"] = DIAGNOSTIC_TESTS_MAP["Heart Attack"]
DIAGNOSTIC_TESTS_MAP["Urinary tract infection"] = DIAGNOSTIC_TESTS_MAP["Urinary Tract Infection"]

URGENCY_RANK: dict[str, int] = {
    "emergency": 4,
    "high": 3,
    "moderate": 2,
    "low": 1,
}


def predict_differential_diagnoses(symptoms: list[str], top_n: int = 5) -> dict[str, Any]:
    """Generate comprehensive differential diagnoses with comparative evidence (Module 3 Component 3)."""
    classifier = DiseaseMLClassifier.get_instance()
    prob_res = classifier.predict_probabilities(symptoms, top_n=top_n)

    candidates: list[dict[str, Any]] = []
    highest_urgency = "low"
    max_urgency_score = 0

    for i, item in enumerate(prob_res["probabilities"]):
        d_name = item["disease"]
        profile = get_disease_profile(d_name)
        urgency = item["urgency_level"]

        # A low-scoring differential must not declare an emergency on its own.
        if item["probability"] >= 0.15 and len(item["matched_symptoms"]) >= 2 and URGENCY_RANK.get(urgency, 1) > max_urgency_score:
            max_urgency_score = URGENCY_RANK.get(urgency, 1)
            highest_urgency = urgency

        if profile:
            primaries = profile["primary_symptoms"]
            matched_set = set(item["matched_symptoms"])
            missing_hallmarks = [s for s in primaries if s not in matched_set]
            m_str = ", ".join(item["matched_symptoms"]) if item["matched_symptoms"] else "general presentation"
            miss_str = ", ".join(missing_hallmarks) if missing_hallmarks else "none"
            rationale = (
                f"Ranked #{i+1} ({item['probability_percent']}% likelihood) based on {len(item['matched_symptoms'])} "
                f"matching symptoms ({m_str}). Expected hallmark symptoms not noted: {miss_str}."
            )
        else:
            missing_hallmarks = []
            rationale = f"Ranked #{i+1} based on general clinical profile similarity."

        tests = DIAGNOSTIC_TESTS_MAP.get(
            d_name, ["Complete Blood Count (CBC)", "Comprehensive Metabolic Panel", "Clinical Assessment"]
        )

        candidates.append({
            "rank": i + 1,
            "disease": d_name,
            "display_name": item["display_name"],
            "category": item["category"],
            "icd10": item["icd10"],
            "urgency_level": urgency,
            "probability": item["probability"],
            "probability_percent": item["probability_percent"],
            "matched_symptoms": item["matched_symptoms"],
            "missing_hallmark_symptoms": missing_hallmarks,
            "clinical_rationale": rationale,
            "recommended_diagnostic_tests": tests,
        })

    if highest_urgency == "emergency":
        triage_guidance = (
            "CRITICAL: Immediate emergency medical evaluation is strongly recommended. "
            "High-risk conditions (such as Acute Myocardial Infarction) are represented in the differential diagnoses."
        )
    elif highest_urgency == "high":
        triage_guidance = (
            "URGENT: Same-day medical consultation is advised. "
            "Active infectious or respiratory pathology requires prompt clinical testing and targeted therapy."
        )
    elif highest_urgency == "moderate":
        triage_guidance = (
            "MODERATE: Clinical consultation is recommended within 24-48 hours for definitive diagnostic confirmation."
        )
    else:
        triage_guidance = (
            "ROUTINE: Monitor clinical trajectory and maintain supportive care. Consult a healthcare provider if symptoms worsen."
        )

    return {
        "query_symptoms": prob_res["evaluated_symptoms"],
        "candidates": candidates,
        "highest_urgency": highest_urgency,
        "total_candidates": len(candidates),
        "clinical_triage_guidance": triage_guidance,
    }


def compute_prediction_confidence(symptoms: list[str]) -> dict[str, Any]:
    """Compute multi-factor prediction confidence score (Module 3 Component 4)."""
    classifier = DiseaseMLClassifier.get_instance()
    prob_res = classifier.predict_probabilities(symptoms, top_n=5)
    candidates = prob_res["probabilities"]

    if not candidates or candidates[0]["disease"] == "Undetermined Non-Specific Presentation":
        return {
            "score_kind": "symptom_alignment_heuristic",
            "clinical_validation": False,
            "confidence_score": 0.0,
            "confidence_percent": 0.0,
            "confidence_level": "Low",
            "margin_of_separation": 0.0,
            "symptom_coverage": 0.0,
            "hallmark_symptoms_present": 0,
            "ambiguity_flag": True,
            "clinical_recommendation": (
                "Low diagnostic confidence: Reported symptoms do not match standardized disease profiles. "
                "Comprehensive general clinical examination required."
            ),
        }

    top_1 = candidates[0]
    top_2 = candidates[1] if len(candidates) > 1 else None

    p1 = top_1["probability"]
    p2 = top_2["probability"] if top_2 else 0.0
    margin = max(0.0, p1 - p2)

    total_symptoms = max(1, len(prob_res["evaluated_symptoms"]))
    matched_symptoms_count = len(top_1["matched_symptoms"])
    symptom_coverage = min(1.0, matched_symptoms_count / total_symptoms)

    hallmarks_count = len(top_1["primary_symptoms_matched"])
    hallmark_factor = 1.0 if hallmarks_count >= 3 else (0.75 if hallmarks_count == 2 else (0.50 if hallmarks_count == 1 else 0.20))

    # Bounded educational alignment heuristic. Do not inflate model probabilities.
    scaled_p1 = float(np.clip(p1, 0.0, 1.0))
    scaled_margin = float(np.clip(margin, 0.0, 1.0))
    raw_confidence = (0.35 * scaled_p1) + (0.25 * scaled_margin) + (0.25 * symptom_coverage) + (0.15 * hallmark_factor)
    confidence_score = float(np.clip(raw_confidence, 0.0, 0.99))
    if total_symptoms < 2 or symptom_coverage < 0.5:
        confidence_score = min(confidence_score, 0.35)
    confidence_percent = round(confidence_score * 100.0, 2)

    ambiguity_flag = margin < 0.15 or total_symptoms < 2 or symptom_coverage < 0.5

    if confidence_score >= 0.65:
        confidence_level = "High"
        recommendation = (
            f"High symptom alignment ({confidence_percent}/100): Presentation aligns with {top_1['display_name']} "
            f"with {hallmarks_count} hallmark symptom(s) confirmed and a decisive margin over alternative differentials."
        )
    elif confidence_score >= 0.40:
        confidence_level = "Moderate"
        alt_name = top_2['display_name'] if top_2 else 'alternative conditions'
        recommendation = (
            f"Moderate symptom alignment ({confidence_percent}/100): {top_1['display_name']} is the leading candidate, "
            f"but symptom overlap with {alt_name} warrants confirmatory clinical testing."
        )
    else:
        confidence_level = "Low"
        recommendation = (
            f"Low symptom alignment ({confidence_percent}/100): Diagnostic ambiguity detected. "
            f"Multiple conditions remain plausible. An expanded history, physical examination, and lab panel are indicated."
        )

    return {
        "score_kind": "symptom_alignment_heuristic",
        "clinical_validation": False,
        "confidence_score": round(confidence_score, 4),
        "confidence_percent": confidence_percent,
        "confidence_level": confidence_level,
        "margin_of_separation": round(margin, 4),
        "symptom_coverage": round(symptom_coverage, 4),
        "hallmark_symptoms_present": hallmarks_count,
        "ambiguity_flag": ambiguity_flag,
        "clinical_recommendation": recommendation + " Diagnostic confidence has not been clinically validated. This is a heuristic alignment score, not a measured chance that the diagnosis is correct.",
    }


def predict_comprehensive_assessment(symptoms: list[str]) -> dict[str, Any]:
    """Execute complete Module 3 pipeline consolidating all 4 clinical components."""
    classifier = DiseaseMLClassifier.get_instance()
    classification = classifier.classify(symptoms)
    prob_res = classifier.predict_probabilities(symptoms, top_n=5)
    diff_res = predict_differential_diagnoses(symptoms, top_n=5)
    conf_res = compute_prediction_confidence(symptoms)

    summary = (
        f"Diagnostic evaluation suggests {classification.display_name} as primary candidate "
        f"({conf_res['confidence_level']} Confidence, {conf_res['confidence_percent']}%). "
        f"Triage status: {diff_res['highest_urgency'].upper()}. "
        f"{conf_res['clinical_recommendation']}"
    )

    return {
        "classification": classification.to_dict(),
        "probabilities": prob_res["probabilities"],
        "differential_diagnoses": diff_res["candidates"],
        "confidence": conf_res,
        "triage_urgency": diff_res["highest_urgency"],
        "clinical_summary": summary,
        "model_information": {
            "model": classifier.metadata["selected_model"],
            "clinical_validation": False,
            "evaluation": "Held-out educational benchmark; no duplicate feature patterns across partitions.",
            "limitations": classifier.metadata["limitations"],
        },
    }
