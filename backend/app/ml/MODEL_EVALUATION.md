# Disease prediction benchmark evaluation

Educational benchmark evaluation; clinical validation has not been performed.

Source: [Disease Prediction Using Machine Learning](https://www.kaggle.com/datasets/kaushil268/disease-prediction-using-machine-learning), version 1. License and checksums: ../data/kaggle/source_manifest.json.

The supplied upstream test file overlaps its training data and is excluded from evaluation. Source records are deduplicated by symptom feature pattern before a reproducible stratified 60/20/20 split. Conflicting labels, duplicates, cross-partition overlap, and changed source checksums cause training to fail.

Training: 182 unique patterns. Validation: 61. Test: 61. Classes: 41. Cross-partition overlap: 0.

Each candidate uses sigmoid calibration with 3-fold cross-validation within training only. Selection uses validation macro F1, then log loss. The selected model is never refitted on validation or test data.

| Model | Validation accuracy | Macro F1 | Log loss |
|---|---:|---:|---:|
| Random Forest | 1.0000 | 1.0000 | 0.6978 |
| Decision Tree | 0.8525 | 0.7813 | 1.5228 |
| Multinomial Naive Bayes | 1.0000 | 1.0000 | 0.6765 |
| Linear SVM | 1.0000 | 1.0000 | 0.7150 |

Selected: **Multinomial Naive Bayes**. Held-out test metrics:

- accuracy: 0.967213
- precision_weighted: 0.967213
- recall_weighted: 0.967213
- f1_weighted: 0.961749
- f1_macro: 0.959350
- log_loss: 0.731186
- multiclass_brier_score: 0.264754

Per-class test support and precision/recall/F1 are recorded in artifacts/model_metadata.json. Small class support means high uncertainty even if benchmark accuracy is high. The previous unsupported 100% clinical-accuracy claim is withdrawn.

This secondary dataset describes disease templates, not a verified clinical cohort. No patient-level or external clinical validation is claimed. Probability calibration is measured only on this benchmark; the separate symptom-alignment confidence score is explicitly heuristic. Prospective clinical data, independent external evaluation, and clinician review remain necessary before medical use.

Reproduce from backend: python -m app.data.prepare_disease_data, then python -m app.ml.train_and_evaluate.
