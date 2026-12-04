# Data sources and reproduction

The application is an educational prototype. Neither the symptom benchmark nor the rule index establishes clinical accuracy, a diagnosis, or a patient's probability of disease.

## Symptom benchmark

- Publisher: KAUSHIL268, [Disease Prediction Using Machine Learning](https://www.kaggle.com/datasets/kaushil268/disease-prediction-using-machine-learning), version 1.
- Dataset license as published: [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) for the database, [DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/) for contents. These terms apply to the imported/processed symptom data, not as a declaration about the application's code license.
- The 4,920 source training rows contain only 304 distinct feature patterns. This is a secondary, template-based teaching benchmark, not a verified patient cohort. The original supplied test file contains 42 rows, 41 of which also appear in source training.
- The supplied test file is excluded. The source training data is deduplicated by all 132 symptom features, checked for conflicting labels, and split reproducibly into 182 training, 61 validation, and 61 testing patterns. Every partition covers all 41 labels; no feature pattern crosses partitions.
- Whitespace and four disease-label aliases are normalized. The complete transformation, source version, archive checksum, file checksums, split seeds and original overlap counts are recorded in `kaggle/source_manifest.json`.
- `kaggle/disease_symptoms.json` describes the published label-to-symptom associations for explanations only. Additional category, broad ICD, and urgency metadata in `disease_dataset.py` are application annotations, not clinical validation. For labels added in this fix, primary profile matches mean the most frequent associated benchmark features, not proven pathognomonic signs. Clinical reference entry points: [NHS conditions](https://www.nhs.uk/conditions/), [NHS stroke](https://www.nhs.uk/conditions/stroke/), [NHS hypoglycaemia](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/).

## Severity weights

- Publisher: Pranay Patil (itachi9604), [Disease Symptom Description Dataset](https://www.kaggle.com/datasets/itachi9604/disease-symptom-description-dataset), version 2.
- The imported `Symptom-severity.csv`, with normalized symptom whitespace, is attributed and distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). No clinical validation of these weights is claimed.
- This replaces the previous randomly generated weights. It is a separate source from the symptom benchmark; the source manifest preserves its own license and archive checksum.

## CDC BRFSS

- Publisher: Centers for Disease Control and Prevention, [BRFSS Prevalence Data](https://data.cdc.gov/Behavioral-Risk-Factors/Behavioral-Risk-Factor-Surveillance-System-BRFSS-P/dttw-5yxu).
- A small 2023 Overall/US snapshot contains six indicators for smoking, inactivity, heavy drinking, diabetes, hypertension, and current asthma. The exact API query, raw-response checksum, retrieval time, question/response identifiers, values, states represented, and source footnotes are preserved in `brfss/reference_2023.json`.
- US rows are explicitly **state/territory medians**, not weighted national estimates. The source reports 52 jurisdictions and no confidence intervals for these medians. See [CDC prevalence help](https://www.cdc.gov/brfss/brfssprevalence/) and the [data.gov record and license](https://catalog.data.gov/dataset/behavioral-risk-factor-surveillance-system-brfss-prevalence-data-2011-to-present).
- License listed by data.gov: ODbL 1.0. This attributed filtered snapshot is distributed on those terms.
- Relevant indicators are returned with each risk assessment and displayed as population context. They do not supply risk-score weights, individual disease probabilities, or emergency thresholds. U.S. survey figures should not be treated as a local reference population for patients elsewhere.
- Invalid, suppressed, ambiguous, or incorrectly scoped records are rejected at import. Normal assessments read the bundled snapshot without network access.

## Reproduce

Run from `backend` using the installed project environment:

```powershell
python -m app.data.prepare_disease_data
python -m app.data.import_brfss
python -m app.ml.train_and_evaluate
```

The first two commands require internet access. For an offline rebuild, pass `--archive` and `--severity-archive` to the symptom importer, and `--source` to the BRFSS importer, using previously downloaded source files. The prediction archive must match the pinned version checksum. Training checks every processed data checksum and rejects duplicate or overlapping feature patterns.

Missing or incompatible model artifacts cause an explicit HTTP 503; request handling never trains a synthetic replacement. Model selection and calibration use only training/validation data. Held-out test metrics and per-class support are published in `../ml/MODEL_EVALUATION.md` and its metadata. Independent clinical data and review remain prerequisites for medical use.
