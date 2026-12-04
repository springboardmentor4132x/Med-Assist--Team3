"""API routes for Module 3: Disease Prediction and Probability Scoring."""

from fastapi import APIRouter, HTTPException, status

from app.schemas.disease_prediction import (
    ComprehensivePredictionResponse,
    DifferentialDiagnosisResponse,
    DiseaseClassificationRequest,
    DiseaseClassificationResponse,
    DiseaseProbabilityResponse,
    PredictionConfidenceDetails,
)
from app.services.disease_ml_service import (
    PredictionModelUnavailable,
    classify_patient_symptoms,
    compute_prediction_confidence,
    predict_comprehensive_assessment,
    predict_differential_diagnoses,
    predict_disease_probabilities,
)

router = APIRouter(prefix="/predictions", tags=["Disease Prediction"])


@router.post(
    "/classify",
    response_model=DiseaseClassificationResponse,
    status_code=status.HTTP_200_OK,
    summary="Classify patient symptoms into the most likely clinical disease",
    description="Takes a list of reported symptoms and runs multi-class machine learning disease classification.",
)
def classify_disease(payload: DiseaseClassificationRequest) -> DiseaseClassificationResponse:
    if not payload.symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one symptom must be provided for disease classification.",
        )

    try:
        result = classify_patient_symptoms(payload.symptoms)
        return DiseaseClassificationResponse(**result.to_dict())
    except PredictionModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Classification engine error: {exc}",
        )


@router.post(
    "/probabilities",
    response_model=DiseaseProbabilityResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate probability scores across candidate diseases",
    description="Takes reported symptoms and computes calibrated posterior probability distribution scores across clinical conditions.",
)
def get_disease_probabilities(payload: DiseaseClassificationRequest) -> DiseaseProbabilityResponse:
    if not payload.symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one symptom must be provided for probability score generation.",
        )

    try:
        result = predict_disease_probabilities(payload.symptoms)
        return DiseaseProbabilityResponse(**result)
    except PredictionModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Probability scoring error: {exc}",
        )


@router.post(
    "/differential",
    response_model=DifferentialDiagnosisResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate multi-disease differential diagnoses with comparative clinical evidence",
    description="Analyzes symptom overlap, missing hallmark features, and ranks candidate diagnoses with diagnostic tests and triage advice.",
)
def get_differential_diagnosis(payload: DiseaseClassificationRequest) -> DifferentialDiagnosisResponse:
    if not payload.symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one symptom must be provided for differential diagnosis analysis.",
        )

    try:
        result = predict_differential_diagnoses(payload.symptoms)
        return DifferentialDiagnosisResponse(**result)
    except PredictionModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Differential diagnosis engine error: {exc}",
        )


@router.post(
    "/confidence",
    response_model=PredictionConfidenceDetails,
    status_code=status.HTTP_200_OK,
    summary="Compute prediction confidence scoring metric and reliability factors",
    description="Evaluates margin of separation, hallmark coverage, and symptom alignment to provide confidence tiers.",
)
def get_prediction_confidence(payload: DiseaseClassificationRequest) -> PredictionConfidenceDetails:
    if not payload.symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one symptom must be provided for confidence scoring.",
        )

    try:
        result = compute_prediction_confidence(payload.symptoms)
        return PredictionConfidenceDetails(**result)
    except PredictionModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Confidence scoring error: {exc}",
        )


@router.post(
    "/comprehensive",
    response_model=ComprehensivePredictionResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate comprehensive clinical assessment consolidating all 4 Module 3 components",
    description="Executes classification, probability distributions, differential diagnosis, and confidence scoring in a unified response.",
)
def get_comprehensive_prediction(payload: DiseaseClassificationRequest) -> ComprehensivePredictionResponse:
    if not payload.symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one symptom must be provided for comprehensive prediction.",
        )

    try:
        result = predict_comprehensive_assessment(payload.symptoms)
        return ComprehensivePredictionResponse(**result)
    except PredictionModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Comprehensive prediction error: {exc}",
        )
