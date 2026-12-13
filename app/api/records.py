from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import AccessStatus, MedicalRecord, Patient, User
from app.schemas.schemas import MedicalRecordCreate, MedicalRecordRead
from app.services.audit_service import write_audit
from app.services.authorization_service import require_patient_access

router = APIRouter(tags=["medical records"])


@router.get("/api/patients/{patient_id}/records", response_model=list[MedicalRecordRead])
def list_records(patient_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[MedicalRecord]:
    if db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    records = db.query(MedicalRecord).filter_by(patient_id=patient_id).all()
    authorized: list[MedicalRecord] = []
    for record in records:
        try:
            require_patient_access(db, current_user, patient_id, record.category)
        except HTTPException:
            write_audit(db, user_id=current_user.id, patient_id=patient_id, action="VIEW_RECORD_DENIED", resource_type="MEDICAL_RECORD", resource_id=record.id, access_status=AccessStatus.DENIED)
            continue
        authorized.append(record)
    db.commit()
    return authorized


@router.post("/api/patients/{patient_id}/records", response_model=MedicalRecordRead, status_code=status.HTTP_201_CREATED)
def create_record(patient_id: str, payload: MedicalRecordCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> MedicalRecord:
    if db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    require_patient_access(db, current_user, patient_id, payload.category, purpose="Create authorized medical record")
    record = MedicalRecord(patient_id=patient_id, created_by=current_user.id, **payload.model_dump())
    db.add(record)
    db.flush()
    write_audit(db, user_id=current_user.id, patient_id=patient_id, action="CREATE_RECORD", resource_type="MEDICAL_RECORD", resource_id=record.id, access_status=AccessStatus.ALLOWED)
    db.commit()
    db.refresh(record)
    return record


@router.get("/api/records/{record_id}", response_model=MedicalRecordRead)
def get_record(record_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> MedicalRecord:
    record = db.get(MedicalRecord, record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medical record not found")
    try:
        require_patient_access(db, current_user, record.patient_id, record.category)
    except HTTPException:
        write_audit(db, user_id=current_user.id, patient_id=record.patient_id, action="VIEW_RECORD_DENIED", resource_type="MEDICAL_RECORD", resource_id=record.id, access_status=AccessStatus.DENIED)
        db.commit()
        raise
    write_audit(db, user_id=current_user.id, patient_id=record.patient_id, action="VIEW_RECORD", resource_type="MEDICAL_RECORD", resource_id=record.id, access_status=AccessStatus.ALLOWED)
    db.commit()
    return record
