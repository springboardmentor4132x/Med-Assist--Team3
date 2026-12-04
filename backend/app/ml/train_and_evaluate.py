"""Reproducible benchmark training: select on validation; evaluate once on test.

Run from backend: python -m app.ml.train_and_evaluate
No downloads, synthetic generation, or production database access occur here.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, f1_score, log_loss, precision_score, recall_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "kaggle"
ARTIFACTS_DIR = BASE_DIR / "ml" / "artifacts"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_partitions(data_dir: Path = DATA_DIR) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    parts = tuple(pd.read_csv(data_dir / name) for name in ["Training.csv", "Validation.csv", "Testing.csv"])
    columns = list(parts[0].columns)
    keys = []
    labels = set(parts[0]["prognosis"])
    for frame in parts:
        if list(frame.columns) != columns or frame.isna().any().any():
            raise ValueError("Partition columns must match and contain no missing values")
        features = frame.drop(columns="prognosis")
        if not features.isin([0, 1]).all().all():
            raise ValueError("Symptom features must be binary")
        if set(frame["prognosis"]) != labels:
            raise ValueError("Every disease class must appear in every partition")
        part_keys = set(map(tuple, features.to_numpy()))
        if len(part_keys) != len(frame):
            raise ValueError("Duplicate symptom patterns within a partition")
        keys.append(part_keys)
    if any(keys[i] & keys[j] for i in range(3) for j in range(i + 1, 3)):
        raise ValueError("Training, validation and testing symptom patterns overlap")
    manifest = json.loads((data_dir / "source_manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["processed_sha256"].items():
        if digest(data_dir / name) != expected:
            raise ValueError(f"Dataset checksum mismatch: {name}; re-import the versioned source")
    return parts


def metrics(model, features, targets) -> dict:
    predicted = model.predict(features)
    probabilities = model.predict_proba(features)
    one_hot = (np.asarray(targets)[:, None] == model.classes_[None, :]).astype(float)
    return {
        "accuracy": float(accuracy_score(targets, predicted)),
        "precision_weighted": float(precision_score(targets, predicted, average="weighted", zero_division=0)),
        "recall_weighted": float(recall_score(targets, predicted, average="weighted", zero_division=0)),
        "f1_weighted": float(f1_score(targets, predicted, average="weighted", zero_division=0)),
        "f1_macro": float(f1_score(targets, predicted, average="macro", zero_division=0)),
        "log_loss": float(log_loss(targets, probabilities, labels=model.classes_)),
        "multiclass_brier_score": float(np.mean(np.sum((probabilities - one_hot) ** 2, axis=1))),
    }


def main() -> None:
    train, validation, test = load_partitions()
    features = list(train.drop(columns="prognosis").columns)
    X_train = train[features].to_numpy(dtype=np.float32)
    y_train = train["prognosis"].to_numpy()
    X_validation = validation[features].to_numpy(dtype=np.float32)
    y_validation = validation["prognosis"].to_numpy()
    folds = min(3, int(train["prognosis"].value_counts().min()))
    if folds < 2:
        raise ValueError("At least two training examples per class are required for calibration")
    candidates = {
        "Random Forest": RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=1),
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "Multinomial Naive Bayes": MultinomialNB(alpha=0.5),
        "Linear SVM": LinearSVC(dual=False, random_state=42),
    }
    models, benchmarks = {}, {}
    for name, estimator in candidates.items():
        model = CalibratedClassifierCV(estimator, method="sigmoid", cv=folds)
        model.fit(X_train, y_train)
        models[name] = model
        benchmarks[name] = metrics(model, X_validation, y_validation)
        print(name, "validation", benchmarks[name], flush=True)
    # Test data is deliberately absent from selection and fitting.
    selected = max(benchmarks, key=lambda name: (benchmarks[name]["f1_macro"], -benchmarks[name]["log_loss"]))
    winner = models[selected]
    X_test = test[features].to_numpy(dtype=np.float32)
    y_test = test["prognosis"].to_numpy()
    test_metrics = metrics(winner, X_test, y_test)
    report_by_class = classification_report(y_test, winner.predict(X_test), output_dict=True, zero_division=0)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(winner, ARTIFACTS_DIR / "disease_model.joblib")
    joblib.dump(features, ARTIFACTS_DIR / "feature_names.joblib")
    metadata = {
        "schema_version": 2, "selected_model": selected, "sklearn_version": sklearn.__version__,
        "total_features": len(features), "total_classes": len(winner.classes_), "classes": list(winner.classes_),
        "trained_timestamp": datetime.now(timezone.utc).isoformat(),
        "data_source": json.loads((DATA_DIR / "source_manifest.json").read_text(encoding="utf-8")),
        "training_rows": len(train), "validation_rows": len(validation), "test_rows": len(test),
        "cross_partition_feature_overlap": 0,
        "selection_partition": "validation", "selection_metric": "macro F1, then log loss",
        "calibration": {"method": "sigmoid", "folds": folds, "fit_partition": "training only"},
        "validation_benchmarks": benchmarks, "metrics": test_metrics, "test_classification_report": report_by_class,
        "clinical_validation": False,
        "limitations": "Small template-based educational benchmark. Distinct patterns are not independent patients. Scores do not establish clinical accuracy or an individual's disease probability.",
        "artifact_sha256": {name: digest(ARTIFACTS_DIR / name) for name in ["disease_model.joblib", "feature_names.joblib"]},
    }
    (ARTIFACTS_DIR / "model_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Disease prediction benchmark evaluation", "",
        "Educational benchmark evaluation; clinical validation has not been performed.", "",
        f"Source: [{metadata['data_source']['dataset']}]({metadata['data_source']['source_url']}), version 1. License and checksums: ../data/kaggle/source_manifest.json.", "",
        "The supplied upstream test file overlaps its training data and is excluded from evaluation. Source records are deduplicated by symptom feature pattern before a reproducible stratified 60/20/20 split. Conflicting labels, duplicates, cross-partition overlap, and changed source checksums cause training to fail.", "",
        f"Training: {len(train)} unique patterns. Validation: {len(validation)}. Test: {len(test)}. Classes: {len(winner.classes_)}. Cross-partition overlap: 0.", "",
        f"Each candidate uses sigmoid calibration with {folds}-fold cross-validation within training only. Selection uses validation macro F1, then log loss. The selected model is never refitted on validation or test data.", "",
        "| Model | Validation accuracy | Macro F1 | Log loss |", "|---|---:|---:|---:|",
    ]
    for name, result in benchmarks.items():
        lines.append(f"| {name} | {result['accuracy']:.4f} | {result['f1_macro']:.4f} | {result['log_loss']:.4f} |")
    lines += ["", f"Selected: **{selected}**. Held-out test metrics:", ""]
    lines += [f"- {name}: {value:.6f}" for name, value in test_metrics.items()]
    lines += [
        "",
        "Per-class test support and precision/recall/F1 are recorded in artifacts/model_metadata.json. Small class support means high uncertainty even if benchmark accuracy is high. The previous unsupported 100% clinical-accuracy claim is withdrawn.", "",
        "This secondary dataset describes disease templates, not a verified clinical cohort. No patient-level or external clinical validation is claimed. Probability calibration is measured only on this benchmark; the separate symptom-alignment confidence score is explicitly heuristic. Prospective clinical data, independent external evaluation, and clinician review remain necessary before medical use.", "",
        "Reproduce from backend: python -m app.data.prepare_disease_data, then python -m app.ml.train_and_evaluate.", "",
    ]
    (BASE_DIR / "ml" / "MODEL_EVALUATION.md").write_text("\n".join(lines), encoding="utf-8")
    print("Selected", selected, "test", test_metrics, flush=True)


if __name__ == "__main__":
    main()
