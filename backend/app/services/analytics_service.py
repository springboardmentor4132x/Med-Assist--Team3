"""Aggregate saved records within an authorized, bounded UTC date range."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HealthReport, User
from app.schemas.analytics import AnalyticsPeriod, AnalyticsScope, DiseaseAnalytics
from app.schemas.disease_prediction import ComprehensivePredictionResponse
from app.services.report_service import authorize_patient


@dataclass(frozen=True)
class AnalyticsQuery:
    start: date
    end: date
    patient_id: int | None
    scope: Literal["patient", "platform"]

    @property
    def since(self) -> datetime:
        return datetime.combine(self.start, time.min, timezone.utc)

    @property
    def until(self) -> datetime:
        return datetime.combine(self.end + timedelta(days=1), time.min, timezone.utc)

    def base(self, notes: list[str]) -> dict:
        return {"generated_at": datetime.now(timezone.utc),
                "period": AnalyticsPeriod(start_date=self.start, end_date=self.end),
                "scope": AnalyticsScope(kind=self.scope, patient_id=self.patient_id), "notes": notes}


def resolve_query(db: Session, actor: User, start: date | None, end: date | None,
                  patient_id: int | None, scope: str) -> AnalyticsQuery:
    end = end or datetime.now(timezone.utc).date()
    start = start or end - timedelta(days=29)
    if start > end or (end - start).days > 365 or end == date.max:
        raise HTTPException(422, "Choose an ordered date range of at most 366 days.")
    if scope == "platform":
        if actor.role != "admin":
            raise HTTPException(403, "Platform analytics require an administrator account.")
        if patient_id is not None:
            raise HTTPException(422, "Do not combine a patient ID with platform scope.")
        patient_id = None
    else:
        if patient_id is None:
            if actor.role != "patient":
                raise HTTPException(422, "Select a patient ID for patient analytics.")
            patient_id = actor.id
        authorize_patient(db, actor, patient_id)
    return AnalyticsQuery(start, end, patient_id, scope)


def record_query(model, query: AnalyticsQuery, owner_column):
    statement = select(model).where(model.created_at >= query.since, model.created_at < query.until)
    return statement.where(owner_column == query.patient_id) if query.patient_id is not None else statement


def counts(counter: Counter, labels: dict | None = None) -> list[dict]:
    return [{"key": key, "label": (labels or {}).get(key, key), "count": count}
            for key, count in sorted(counter.items(), key=lambda item: (-item[1], item[0]))]


def daily_counts(query: AnalyticsQuery, counter: Counter) -> list[dict]:
    return [{"date": query.start + timedelta(days=day),
             "count": counter[query.start + timedelta(days=day)]}
            for day in range((query.end - query.start).days + 1)]


def disease_analytics(db: Session, query: AnalyticsQuery) -> DiseaseAnalytics:
    statement = record_query(HealthReport, query, HealthReport.patient_id).where(
        HealthReport.report_type == "disease_prediction").order_by(HealthReport.created_at.desc(), HealthReport.id.desc())
    total = invalid = valid = 0
    represented = set()
    conditions, days, labels = Counter(), Counter(), {}
    for report in db.scalars(statement.execution_options(yield_per=200)):
        total += 1
        try:
            payload = report.payload
            prediction = ComprehensivePredictionResponse.model_validate(payload["data"]["prediction"])
            source = next(item for item in payload["sources"] if item.get("kind") == "symptom_assessment")
            source_id = source["id"]
            if not isinstance(source_id, int) or isinstance(source_id, bool) or source_id < 1:
                raise ValueError("Invalid source ID")
        except (ValidationError, KeyError, TypeError, ValueError, AttributeError, StopIteration):
            invalid += 1
            continue
        valid += 1
        key = (report.patient_id, source_id)
        if key in represented:
            continue
        represented.add(key)
        classification = prediction.classification
        conditions[classification.predicted_disease] += 1
        labels[classification.predicted_disease] = classification.display_name
        days[report.created_at.date()] += 1
    return DiseaseAnalytics(**query.base([
        "Counts describe saved prediction reports generated in the selected UTC period, not every prediction request.",
        "Each symptom check contributes its latest valid report in this period once; repeated reports are counted separately.",
        "Possible conditions are model outputs, not confirmed diagnoses or disease prevalence. Clinical accuracy has not been established.",
    ]), saved_reports=total, distinct_checks=len(represented), repeated_reports=valid-len(represented),
        invalid_reports=invalid, conditions=counts(conditions, labels), daily=daily_counts(query, days))
