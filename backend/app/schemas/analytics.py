"""Descriptive analytics of saved records, never clinical outcome estimates."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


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


class PopulationIndicator(BaseModel):
    id: str
    topic: str
    question: str
    response: str
    percent: float = Field(ge=0, le=100)
    states_in_summary: int
    source_footnote: str


class PopulationReference(BaseModel):
    source: str
    source_url: HttpUrl
    year: int
    geography: str
    population: str
    statistic: str
    use: str
    retrieved_at: datetime
    license: str
    license_url: HttpUrl
    indicators: list[PopulationIndicator]


class HealthcareInsights(AnalyticsBase):
    risk_records: int
    categorized_records: int
    full_risk_snapshots: int
    legacy_risk_records: int
    uncategorized_risk_records: int
    invalid_risk_records: int
    emergency_flags: int
    care_plans: int
    risk_categories: list[CountItem]
    specialists: list[CountItem]
    daily_care_plans: list[DailyCount]
    population_reference: PopulationReference | None
    population_reference_error: str | None


class DurationSummary(BaseModel):
    mean_ms: float | None
    p50_ms: float | None
    p95_ms: float | None


class EndpointPerformance(DurationSummary):
    method: str
    route: str
    requests: int
    server_errors: int


class SystemReadiness(BaseModel):
    database: Literal['available', 'unavailable']
    model_artifacts: Literal['verified', 'unavailable']
    model_name: str | None
    status: Literal['available', 'degraded']
    note: str


class SystemPerformance(DurationSummary):
    generated_at: datetime
    worker_id: str
    process_started_at: datetime
    uptime_seconds: float
    window_minutes: int
    observation_seconds: float
    sample_capacity: int
    sample_limited: bool
    capacity_drops_since_start: int
    requests: int
    client_errors: int
    server_errors: int
    server_error_percent: float | None
    requests_per_minute: float | None
    statuses: list[CountItem]
    endpoints: list[EndpointPerformance]
    other_endpoint_requests: int
    readiness: SystemReadiness
    notes: list[str]
