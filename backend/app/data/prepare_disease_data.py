"""Import versioned, attributed benchmark data; never generate patient records.

Run from backend: python -m app.data.prepare_disease_data
The upstream Kaggle benchmark is a secondary, template-based teaching dataset,
not a clinically validated patient cohort. Its supplied test file overlaps training.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pandas as pd
from sklearn.model_selection import train_test_split

DATA_DIR = Path(__file__).resolve().parent / "kaggle"
DATASET_URL = "https://www.kaggle.com/datasets/kaushil268/disease-prediction-using-machine-learning"
ARCHIVE_URL = "https://www.kaggle.com/api/v1/datasets/download/kaushil268/disease-prediction-using-machine-learning?datasetVersionNumber=1"
ARCHIVE_SHA256 = "b78d66edfe9e30b6b11e919d2a6b322db73b9c17c2c4ca3b14bf6c43b287c415"
SEVERITY_URL = "https://www.kaggle.com/api/v1/datasets/download/itachi9604/disease-symptom-description-dataset?datasetVersionNumber=2"
SEVERITY_ARCHIVE_SHA256 = "327bd46217bbeeafc30c8b0e1670fff620205fd1f15df210cf607055d9493efd"
LABEL_ALIASES = {
    "hepatitis A": "Hepatitis A",
    "Peptic ulcer diseae": "Peptic Ulcer",
    "Heart attack": "Heart Attack",
    "Urinary tract infection": "Urinary Tract Infection",
}
FEATURE_ALIASES = {"spotting_ urination": "spotting_urination", "foul_smell_of urine": "foul_smell_of_urine", "dischromic _patches": "dischromic_patches"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": "MedAssist-Academic-Data-Import/1.0"}), timeout=60) as response:
        return response.read()


def normalize_frame(raw: pd.DataFrame) -> pd.DataFrame:
    frame = raw.loc[:, ~raw.columns.str.startswith("Unnamed")].copy()
    frame.columns = [FEATURE_ALIASES.get(c.strip(), c.strip()) for c in frame.columns]
    frame["prognosis"] = frame["prognosis"].str.strip().replace(LABEL_ALIASES)
    features = frame.drop(columns="prognosis")
    if features.shape[1] != 132 or features.columns.duplicated().any():
        raise ValueError("Expected 132 distinct symptom features")
    if frame.isna().any().any() or not features.isin([0, 1]).all().all():
        raise ValueError("Symptom dataset must contain complete binary records")
    frame[features.columns] = features.astype(int)
    return frame


def split_unique_records(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split unique feature patterns, so duplicate templates cannot cross partitions."""
    features = list(frame.drop(columns="prognosis").columns)
    if frame.groupby(features, dropna=False)["prognosis"].nunique().max() > 1:
        raise ValueError("The same feature pattern has conflicting disease labels")
    unique = frame.drop_duplicates(subset=features).reset_index(drop=True)
    train_val, test = train_test_split(unique, test_size=0.20, stratify=unique["prognosis"], random_state=42)
    train, validation = train_test_split(train_val, test_size=0.25, stratify=train_val["prognosis"], random_state=43)
    return tuple(part.reset_index(drop=True) for part in (train, validation, test))


def prepare_data(archive: bytes, severity_archive: bytes, output_dir: Path = DATA_DIR) -> dict:
    if sha256(archive) != ARCHIVE_SHA256:
        raise ValueError("Version 1 dataset checksum changed; review the source before importing")
    if sha256(severity_archive) != SEVERITY_ARCHIVE_SHA256:
        raise ValueError("Version 2 severity checksum changed; review the source before importing")
    output_dir.mkdir(parents=True, exist_ok=True)
    with ZipFile(io.BytesIO(archive)) as zipped:
        source_train = normalize_frame(pd.read_csv(io.BytesIO(zipped.read("Training.csv"))))
        supplied_test = normalize_frame(pd.read_csv(io.BytesIO(zipped.read("Testing.csv"))))
    train, validation, test = split_unique_records(source_train)
    source_keys = set(map(tuple, source_train.to_numpy()))
    overlap = sum(tuple(row) in source_keys for row in supplied_test.to_numpy())
    for name, frame in [("Training.csv", train), ("Validation.csv", validation), ("Testing.csv", test)]:
        frame.to_csv(output_dir / name, index=False, lineterminator="\n")
    # Published dataset associations used only for explaining the benchmark's labels.
    catalog = {}
    for disease, records in source_train.groupby("prognosis"):
        means = records.drop(columns="prognosis").mean().sort_values(ascending=False)
        catalog[disease] = [str(name) for name, value in means.items() if value > 0]
    (output_dir / "disease_symptoms.json").write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8", newline="\n")
    with ZipFile(io.BytesIO(severity_archive)) as zipped:
        name = next(name for name in zipped.namelist() if name.lower().endswith("symptom-severity.csv"))
        severity_bytes = zipped.read(name)
        rows = csv.DictReader(io.StringIO(severity_bytes.decode("utf-8-sig")))
        with (output_dir / "Symptom-severity.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["Symptom", "weight"])
            for row in rows:
                symptom = row["Symptom"].strip()
                writer.writerow([FEATURE_ALIASES.get(symptom, symptom), int(row["weight"])])
    manifest = {
        "dataset": "Disease Prediction Using Machine Learning",
        "publisher": "KAUSHIL268", "source_url": DATASET_URL,
        "download_url": ARCHIVE_URL, "version": 1, "archive_sha256": sha256(archive),
        "license": "ODbL-1.0 database / DbCL-1.0 contents",
        "license_urls": ["https://opendatacommons.org/licenses/odbl/1-0/", "https://opendatacommons.org/licenses/dbcl/1-0/"],
        "data_kind": "secondary template-based educational benchmark; no verified patient cohort",
        "source_training_rows": len(source_train), "unique_feature_patterns": len(train) + len(validation) + len(test),
        "supplied_test_rows": len(supplied_test), "supplied_test_overlap_with_source_training": overlap,
        "supplied_test_used_for_evaluation": False,
        "split": {"training": len(train), "validation": len(validation), "testing": len(test), "method": "deduplicate binary feature patterns, then stratified 60/20/20 split", "seeds": [42, 43]},
        "severity_source": {"publisher": "Pranay Patil (itachi9604)", "url": "https://www.kaggle.com/datasets/itachi9604/disease-symptom-description-dataset", "version": 2, "archive_sha256": sha256(severity_archive), "license": "CC-BY-SA-4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/", "clinical_validation": False},
        "processed_sha256": {name: sha256((output_dir / name).read_bytes()) for name in ["Training.csv", "Validation.csv", "Testing.csv", "Symptom-severity.csv", "disease_symptoms.json"]},
    }
    (output_dir / "source_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Previously downloaded version 1 Kaggle ZIP")
    parser.add_argument("--severity-archive", type=Path, help="Previously downloaded version 2 severity ZIP")
    args = parser.parse_args()
    archive = args.archive.read_bytes() if args.archive else download(ARCHIVE_URL)
    severity = args.severity_archive.read_bytes() if args.severity_archive else download(SEVERITY_URL)
    print(json.dumps(prepare_data(archive, severity), indent=2))


if __name__ == "__main__":
    main()
