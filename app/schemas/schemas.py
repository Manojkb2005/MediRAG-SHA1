from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.models import ConsentStatus, RecordCategory, UserRole


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(ORMModel):
    id: str
    full_name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    email: str
    password: str = Field(min_length=8, max_length=128)
    role: UserRole


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    role: UserRole | None = None
    is_active: bool | None = None


class PatientCreate(BaseModel):
    patient_reference: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=2, max_length=200)
    date_of_birth: date
    gender: str = Field(min_length=1, max_length=30)


class PatientRead(ORMModel):
    id: str
    patient_reference: str
    full_name: str
    date_of_birth: date
    gender: str
    created_at: datetime
    updated_at: datetime


class MedicalRecordCreate(BaseModel):
    category: RecordCategory
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1)
    record_date: date


class MedicalRecordRead(ORMModel):
    id: str
    patient_id: str
    category: RecordCategory
    title: str
    content: str
    record_date: date
    created_by: str
    created_at: datetime
    updated_at: datetime


class AccessGrantCreate(BaseModel):
    patient_id: str
    user_id: str
    permitted_categories: list[RecordCategory]
    purpose: str = Field(min_length=1, max_length=200)
    consent_status: ConsentStatus = ConsentStatus.GRANTED
    expires_at: datetime | None = None


class AccessGrantRead(ORMModel):
    id: str
    patient_id: str
    user_id: str
    permitted_categories: list[str]
    purpose: str
    consent_status: ConsentStatus
    expires_at: datetime | None
    created_at: datetime


class AuditLogRead(ORMModel):
    id: str
    user_id: str | None
    patient_id: str | None
    action: str
    resource_type: str
    resource_id: str | None
    purpose: str | None
    access_status: str
    timestamp: datetime
