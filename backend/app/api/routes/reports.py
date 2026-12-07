"""Authenticated Module 6 report creation, listing and immutable retrieval."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models import User
from app.schemas.reports import DiseaseReportRequest, RiskReportRequest, PatientSummaryRequest, ReportDetail, ReportListItem, ReportType
from app.services.report_service import create_disease_report, create_risk_report, create_patient_summary, get_report, list_reports

router = APIRouter(prefix="/reports", tags=["Health Reports"])


def private_response(response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"


@router.post("/disease-prediction", response_model=ReportDetail, status_code=201)
def generate_disease_report(payload: DiseaseReportRequest, response: Response,
                            db: Session = Depends(get_db), actor: User = Depends(get_current_user)):
    private_response(response)
    return create_disease_report(db, actor, payload.symptom_assessment_id)


@router.get("", response_model=list[ReportListItem])
def get_reports(response: Response, patient_id: int | None = Query(None, gt=0),
                report_type: ReportType | None = None, limit: int = Query(50, ge=1, le=100),
                offset: int = Query(0, ge=0), db: Session = Depends(get_db),
                actor: User = Depends(get_current_user)):
    private_response(response)
    return list_reports(db, actor, patient_id if patient_id is not None else actor.id, report_type, limit, offset)


@router.get("/{report_id}", response_model=ReportDetail)
def get_saved_report(report_id: UUID, response: Response, db: Session = Depends(get_db),
                     actor: User = Depends(get_current_user)):
    private_response(response)
    return get_report(db, actor, str(report_id))


@router.post("/risk-assessment", response_model=ReportDetail, status_code=201)
def generate_risk_report(payload: RiskReportRequest, response: Response,
                         db: Session = Depends(get_db), actor: User = Depends(get_current_user)):
    private_response(response)
    return create_risk_report(db, actor, payload.risk_assessment_id)


@router.post("/patient-summary", response_model=ReportDetail, status_code=201)
def generate_patient_summary(payload: PatientSummaryRequest, response: Response,
                              db: Session = Depends(get_db), actor: User = Depends(get_current_user)):
    private_response(response)
    return create_patient_summary(db, actor, payload.patient_id if payload.patient_id is not None else actor.id)
