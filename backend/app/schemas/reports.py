"""Report inputs accept source IDs, never client-authored medical results."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ReportType = Literal["disease_prediction", "risk_assessment", "patient_summary"]
ReportSourceKind = Literal["symptom_assessment", "risk_assessment"]


class ReportSourceItem(BaseModel):
    id: int
    kind: ReportSourceKind
    recorded_at: datetime
    label: str


class DiseaseReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    symptom_assessment_id: int = Field(gt=0, strict=True)


class ReportPatient(BaseModel):
    id: int
    full_name: str


class RiskReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    risk_assessment_id: int = Field(gt=0, strict=True)


class PatientSummaryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: int | None = Field(default=None, gt=0, strict=True)


class ReportSource(BaseModel):
    kind: str
    id: int | str
    recorded_at: datetime
    note: str


class ReportField(BaseModel):
    label: str
    value: str


class ReportSection(BaseModel):
    title: str
    fields: list[ReportField]


class ReportListItem(BaseModel):
    id: str
    patient_id: int
    report_type: ReportType
    title: str
    created_at: datetime


class ReportDetail(ReportListItem):
    schema_version: int = 1
    clinical_validation: Literal[False] = False
    clinical_disclaimer: str
    patient: ReportPatient
    sources: list[ReportSource]
    sections: list[ReportSection]
    data: dict[str, Any]
