from datetime import date

from pydantic import BaseModel, Field


class StructuredSearchRequest(BaseModel):
    patient_id: str
    category: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    limit: int = Field(default=20, ge=1, le=100)


class RAGQueryRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    patient_reference: str | None = Field(default=None, max_length=50)
    category: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    limit: int = Field(default=10, ge=1, le=50)
