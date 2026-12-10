"""Private analytics with patient ownership and administrator-only platform scope."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.models import User, UserRole
from app.schemas.analytics import DiseaseAnalytics, SymptomAnalytics
from app.services.analytics_service import AnalyticsQuery, disease_analytics, symptom_analytics, resolve_query
from app.schemas.analytics import HealthcareInsights
from app.services.healthcare_analytics_service import healthcare_insights
from app.schemas.analytics import SystemPerformance
from app.services.performance_service import system_readiness

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def analytics_query(start_date: date | None = None, end_date: date | None = None,
                    patient_id: int | None = Query(None, gt=0),
                    scope: Literal["patient", "platform"] = "patient",
                    db: Session = Depends(get_db), actor: User = Depends(get_current_user)) -> AnalyticsQuery:
    return resolve_query(db, actor, start_date, end_date, patient_id, scope)


def private_response(response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Vary"] = "Authorization"


@router.get("/disease-predictions", response_model=DiseaseAnalytics)
def get_disease_analytics(response: Response, query: AnalyticsQuery = Depends(analytics_query),
                          db: Session = Depends(get_db)):
    private_response(response)
    return disease_analytics(db, query)


@router.get("/symptom-trends", response_model=SymptomAnalytics)
def get_symptom_analytics(response: Response, query: AnalyticsQuery = Depends(analytics_query),
                          db: Session = Depends(get_db)):
    private_response(response)
    return symptom_analytics(db, query)


@router.get("/healthcare-insights", response_model=HealthcareInsights)
def get_healthcare_insights(response: Response, query: AnalyticsQuery = Depends(analytics_query),
                            db: Session = Depends(get_db)):
    private_response(response)
    return healthcare_insights(db, query)


@router.get('/system-performance', response_model=SystemPerformance)
def get_system_performance(request: Request, response: Response, window_minutes: int = Query(15, ge=1, le=60),
                            db: Session = Depends(get_db), _admin: User = Depends(require_roles(UserRole.ADMIN))):
    private_response(response)
    return {**request.app.state.performance_monitor.snapshot(window_minutes), 'readiness': system_readiness(db)}
