from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.models import ProcessingStatus


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    filename: str
    file_type: str
    checksum: str
    processing_status: ProcessingStatus
    processing_error: str | None
    uploaded_by: str
    created_at: datetime


class DocumentStatusRead(BaseModel):
    id: str
    processing_status: ProcessingStatus
    processing_error: str | None
