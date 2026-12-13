from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import AccessStatus, Patient, PatientAccessGrant, User, UserRole
from app.schemas.schemas import PatientCreate, PatientRead
from app.services.audit_service import write_audit
from app.services.authorization_service import require_admin

router = APIRouter(prefix="/api/patients", tags=["patients"])


def authorized_patient_ids(db: Session, user: User) -> set[str]:
    if user.role == UserRole.ADMIN:
        return set()
    return set(
        db.execute(
            select(PatientAccessGrant.patient_id).where(
                PatientAccessGrant.user_id == user.id,
                PatientAccessGrant.consent_status == "GRANTED",
            )
        ).scalars()
    )


@router.get("", response_model=list[PatientRead])
def list_patients(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[Patient]:
    if current_user.role == UserRole.ADMIN:
        return db.query(Patient).order_by(Patient.full_name).all()
    patient_ids = authorized_patient_ids(db, current_user)
    if not patient_ids:
        return []
    return db.query(Patient).filter(Patient.id.in_(patient_ids)).order_by(Patient.full_name).all()


@router.post("", response_model=PatientRead, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Patient:
    require_admin(current_user)
    if db.query(Patient).filter_by(patient_reference=payload.patient_reference).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Patient reference is already registered")
    patient = Patient(**payload.model_dump())
    db.add(patient)
    db.flush()
    write_audit(db, user_id=current_user.id, patient_id=patient.id, action="CREATE_PATIENT", resource_type="PATIENT", resource_id=patient.id, access_status=AccessStatus.ALLOWED)
    db.commit()
    db.refresh(patient)
    return patient


@router.get("/{patient_id}", response_model=PatientRead)
def get_patient(patient_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    if current_user.role == UserRole.ADMIN:
        return patient
    if patient_id not in authorized_patient_ids(db, current_user):
        write_audit(db, user_id=current_user.id, patient_id=patient_id, action="VIEW_PATIENT_DENIED", resource_type="PATIENT", resource_id=patient_id, access_status=AccessStatus.DENIED)
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Patient access is not authorized")
    write_audit(db, user_id=current_user.id, patient_id=patient_id, action="VIEW_PATIENT", resource_type="PATIENT", resource_id=patient_id, access_status=AccessStatus.ALLOWED)
    db.commit()
    return patient


@router.patch("/{patient_id}", response_model=PatientRead)
def update_patient(patient_id: str, payload: PatientCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Patient:
    require_admin(current_user)
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(patient, field, value)
    write_audit(db, user_id=current_user.id, patient_id=patient_id, action="UPDATE_PATIENT", resource_type="PATIENT", resource_id=patient_id, access_status=AccessStatus.ALLOWED)
    db.commit()
    db.refresh(patient)
    return patient
