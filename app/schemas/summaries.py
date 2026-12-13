from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


SummaryType = Literal[
    "GENERAL",
    "DOCTOR",
    "NURSE",
    "PHARMACIST",
    "INSURANCE",
]


class SummaryGenerateRequest(BaseModel):
    patient_reference: str = Field(min_length=2, max_length=50)
    summary_type: SummaryType = "GENERAL"
    category: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    limit: int = Field(default=10, ge=1, le=50)


class SummaryHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    summary_type: str
    source_references: list
    generated_summary: str
    model_name: str
    created_at: datetime
