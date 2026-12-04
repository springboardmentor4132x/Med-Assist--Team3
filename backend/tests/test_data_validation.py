"""Regression coverage for data leakage, model availability and survey provenance."""
import json
from pathlib import Path
import shutil

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.data.import_brfss import build_reference
from app.data.prepare_disease_data import split_unique_records
from app.ml.train_and_evaluate import DATA_DIR, load_partitions
from app.services.brfss_service import load_brfss_reference, population_context
from app.services.disease_ml_service import (
    DiseaseMLClassifier, PredictionModelUnavailable, compute_prediction_confidence, get_disease_profile,
)
from app.services.health_risk_service import calculate_health_risk


def test_all_partitions_are_unique_disjoint_and_cover_every_class():
    train, validation, test = load_partitions()
    assert [len(part) for part in (train, validation, test)] == [182, 61, 61]
    assert len(set(train.prognosis)) == 41
    keys = [set(map(tuple, part.drop(columns="prognosis").to_numpy())) for part in (train, validation, test)]
    assert not (keys[0] & keys[1] or keys[0] & keys[2] or keys[1] & keys[2])
    metadata = DiseaseMLClassifier.get_instance().metadata
    assert metadata["selection_partition"] == "validation"
    assert metadata["calibration"]["fit_partition"] == "training only"
    assert metadata["clinical_validation"] is False
    assert metadata["data_source"]["supplied_test_used_for_evaluation"] is False
    assert metadata["test_rows"] == len(test)


def test_training_rejects_cross_partition_leakage(tmp_path: Path):
    for file in DATA_DIR.iterdir():
        if file.is_file():
            shutil.copyfile(file, tmp_path / file.name)
    training = pd.read_csv(tmp_path / "Training.csv")
    testing = pd.read_csv(tmp_path / "Testing.csv")
    testing.iloc[0] = training.iloc[0]
    testing.to_csv(tmp_path / "Testing.csv", index=False)
    with pytest.raises(ValueError, match="overlap|Every disease"):
        load_partitions(tmp_path)


def test_preparation_rejects_conflicting_labels():
    with pytest.raises(ValueError, match="conflicting"):
        split_unique_records(pd.DataFrame({"cough": [1, 1], "prognosis": ["A", "B"]}))


def test_every_model_class_has_complete_metadata_and_benchmark_symptoms():
    classifier = DiseaseMLClassifier.get_instance()
    assert len(classifier.classes) == 41
    for disease in classifier.classes:
        profile = get_disease_profile(disease)
        assert profile is not None, disease
        assert profile["category"] != "General", disease
        assert profile["icd10"] not in ("", "R69"), disease
        assert profile["primary_symptoms"], disease
    assert get_disease_profile("Paralysis (brain hemorrhage)")["urgency_level"] == "emergency"


def test_unknown_symptoms_do_not_claim_one_hundred_percent_certainty():
    result = DiseaseMLClassifier.get_instance().predict_probabilities(["invented_symptom_xyz"])
    assert result["top_prediction"]["probability_percent"] == 0
    confidence = compute_prediction_confidence(["invented_symptom_xyz"])
    assert confidence["confidence_score"] == 0
    assert confidence["clinical_validation"] is False
    assert confidence["score_kind"] == "symptom_alignment_heuristic"


def test_duplicate_aliases_cannot_inflate_prediction_confidence():
    unique = compute_prediction_confidence(["high_fever", "cough"])
    duplicate = compute_prediction_confidence(["high_fever", "fever", "cough", "cough"])
    assert unique == duplicate


def test_missing_or_changed_artifacts_never_trigger_synthetic_training(tmp_path: Path):
    with pytest.raises(PredictionModelUnavailable):
        DiseaseMLClassifier(tmp_path)
    artifact_dir = DATA_DIR.parent.parent / "ml" / "artifacts"
    for name in ("model_metadata.json", "disease_model.joblib", "feature_names.joblib"):
        shutil.copyfile(artifact_dir / name, tmp_path / name)
    with (tmp_path / "disease_model.joblib").open("ab") as handle:
        handle.write(b"changed")
    with pytest.raises(PredictionModelUnavailable):
        DiseaseMLClassifier(tmp_path)


def test_unavailable_model_is_reported_as_503_for_every_endpoint(client: TestClient, monkeypatch):
    def unavailable():
        raise PredictionModelUnavailable("Prediction model unavailable")
    monkeypatch.setattr(DiseaseMLClassifier, "get_instance", unavailable)
    for endpoint in ("classify", "probabilities", "differential", "confidence", "comprehensive"):
        response = client.post(f"/api/v1/predictions/{endpoint}", json={"symptoms": ["cough"]})
        assert response.status_code == 503
        assert "unavailable" in response.json()["detail"]


def test_brfss_is_attributed_population_context_and_does_not_change_score():
    history = {"chronic_conditions": ["diabetes"], "lifestyle_factors": {"smoking_status": "current"}}
    result = calculate_health_risk({"symptoms": ["cough"]}, history)
    assert result["risk_score"] == 25  # 5 symptom + 10 condition + 10 smoking
    assert result["risk_score"] == sum(f["points"] for f in result["contributing_factors"])
    assert result["clinical_validation"] is False
    context = result["population_context"]
    assert context["year"] == 2023
    assert context["source_url"].startswith("https://data.cdc.gov/")
    assert "median" in context["statistic"]
    smoker = next(row for row in context["indicators"] if row["id"] == "current_smoking")
    assert smoker["percent"] == 12.1
    assert smoker["states_in_summary"] == 52
    assert "no confidence intervals" in smoker["source_footnote"]
    context["indicators"][0]["percent"] = 999
    assert all(row["percent"] <= 100 for row in population_context(history)["indicators"])


def test_brfss_import_rejects_suppression_and_wrong_year():
    reference = load_brfss_reference()
    rows = [{
        "year": "2023", "locationabbr": "US", "break_out": "Overall", "data_value_type": "Crude Prevalence",
        "questionid": item["question_id"], "response": item["response"], "data_value": str(item["percent"]),
        "topic": item["topic"], "question": item["question"], "sample_size": str(item["states_in_summary"]),
        "data_value_footnote": item["source_footnote"],
    } for item in reference["indicators"].values()]
    assert len(build_reference(json.dumps(rows).encode())["indicators"]) == 6
    rows[0]["data_value_footnote"] = "Suppressed"
    with pytest.raises(ValueError):
        build_reference(json.dumps(rows).encode())
    rows[0]["year"] = "2022"
    with pytest.raises(ValueError):
        build_reference(json.dumps(rows).encode())


def test_duplicate_history_values_do_not_inflate_risk():
    unique = calculate_health_risk({"symptoms": ["cough"]}, {"chronic_conditions": ["asthma"], "family_history": ["diabetes"]})
    duplicate = calculate_health_risk({"symptoms": ["cough", " Cough "]}, {"chronic_conditions": ["asthma", "Asthma"], "family_history": ["diabetes", "Diabetes"]})
    assert unique["risk_score"] == duplicate["risk_score"] == 20


@pytest.mark.parametrize("count", [0, 1, 5, 50])
def test_risk_index_stays_bounded_and_explained(count):
    values = [f"factor_{i}" for i in range(count)]
    result = calculate_health_risk({"symptoms": values}, {
        "chronic_conditions": values, "family_history": values,
        "lifestyle_factors": {"smoking_status": "current", "physical_activity": "sedentary", "alcohol_consumption": "heavy"},
    })
    assert 0 <= result["risk_score"] <= 100
    assert result["risk_score"] == sum(f["points"] for f in result["contributing_factors"])
    assert result["status"] == "provisional"
