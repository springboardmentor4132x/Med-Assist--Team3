"""Requests and responses for explicit provider approval and patient consent."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, field_validator


class AccessStatus(BaseModel):
    role: str
    provider_approved: bool


class ProviderSummary(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: Literal["doctor", "clinic"]
    provider_approved: bool


class ProviderGrantSummary(ProviderSummary):
    granted_at: datetime


class PatientAccessSummary(BaseModel):
    id: int
    full_name: str


class ProviderApprovalRequest(BaseModel):
    approved: bool


class PatientAccessRequest(BaseModel):
    provider_email: EmailStr

    @field_validator("provider_email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()
