"""Descriptive analytics of saved records, never clinical outcome estimates."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class AnalyticsPeriod(BaseModel):
    start_date: date
    end_date: date
    time_zone: Literal["UTC"] = "UTC"


class AnalyticsScope(BaseModel):
    kind: Literal["patient", "platform"]
    patient_id: int | None = None


class CountItem(BaseModel):
    key: str
    label: str
    count: int


class DailyCount(BaseModel):
    date: date
    count: int


class AnalyticsBase(BaseModel):
    generated_at: datetime
    period: AnalyticsPeriod
    scope: AnalyticsScope
    notes: list[str]


class DiseaseAnalytics(AnalyticsBase):
    saved_reports: int
    distinct_checks: int
    repeated_reports: int
    invalid_reports: int
    conditions: list[CountItem]
    daily: list[DailyCount]


class SymptomAnalytics(AnalyticsBase):
    saved_checks: int
    valid_checks: int
    invalid_checks: int
    symptom_mentions: int
    symptoms: list[CountItem]
    categories: list[CountItem]
    severities: list[CountItem]
    daily: list[DailyCount]
