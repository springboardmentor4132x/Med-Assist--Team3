"""API routes for Module 4 (Component 1): Symptom Severity Evaluation."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.schemas.severity import SeverityEvaluationRequest, SeverityEvaluationResponse
from app.services.severity_service import (
    evaluate_symptom_severity,
    load_kaggle_severity_weights,
)

router = APIRouter(prefix="/risk/severity", tags=["Risk Severity Evaluation"])


@router.post(
    "/evaluate",
    response_model=SeverityEvaluationResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate clinical severity score and organ system burden",
    description=(
        "Computes standardized clinical severity weights (1-7 scale), applies subjective intensity "
        "and duration persistence multipliers, and returns organ-system burden metrics."
    ),
)
def evaluate_severity_endpoint(
    payload: SeverityEvaluationRequest,
) -> SeverityEvaluationResponse:
    if not payload.symptoms:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one symptom must be provided for severity evaluation.",
        )

    try:
        return evaluate_symptom_severity(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Severity evaluation engine error: {exc}",
        )


@router.get(
    "/weights",
    summary="Retrieve standardized clinical symptom severity weights",
    description="Returns standardized 1-7 clinical severity weights sourced from the clinical symptom severity dataset.",
)
def get_severity_weights_catalog() -> dict[str, Any]:
    weights = load_kaggle_severity_weights()
    return {
        "total_symptoms": len(weights),
        "weight_scale": {"min": 1, "max": 7},
        "weights": weights,
    }
