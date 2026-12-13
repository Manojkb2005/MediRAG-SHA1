from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.models import (
    ConsentStatus,
    PatientAccessGrant,
    PatientCareRelationship,
    RecordCategory,
    User,
    UserRole,
)


ROLE_CATEGORIES: dict[UserRole, set[RecordCategory]] = {
    UserRole.DOCTOR: set(RecordCategory),
    UserRole.NURSE: {
        RecordCategory.MEDICAL_HISTORY,
        RecordCategory.LAB_REPORT,
        RecordCategory.VITALS,
        RecordCategory.ALLERGY,
        RecordCategory.PRESCRIPTION,
        RecordCategory.DISCHARGE_SUMMARY,
        RecordCategory.OTHER,
    },
    UserRole.PHARMACIST: {RecordCategory.PRESCRIPTION, RecordCategory.ALLERGY, RecordCategory.MEDICAL_HISTORY},
    UserRole.INSURANCE_PROVIDER: {RecordCategory.INSURANCE, RecordCategory.BILLING},
}


def require_admin(user: User) -> None:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator role required")


def require_patient_access(
    db: Session,
    user: User,
    patient_id: str,
    category: RecordCategory,
    purpose: str = "Clinical record access",
) -> None:
    if user.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator lacks clinical access")

    role_categories = ROLE_CATEGORIES.get(user.role)
    if role_categories is None or category not in role_categories:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role is not permitted to access this category")

    relationship = db.query(PatientCareRelationship).filter_by(
        user_id=user.id,
        patient_id=patient_id,
        active=True,
    ).first()
    if relationship is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No authorized care relationship")

    grant = db.query(PatientAccessGrant).filter_by(
        patient_id=patient_id,
        user_id=user.id,
        consent_status=ConsentStatus.GRANTED,
    ).first()
    if grant is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No granted patient access")
    if grant.expires_at is not None and grant.expires_at <= datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Patient access grant has expired")
    if category.value not in grant.permitted_categories:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Category is not permitted by patient grant")
