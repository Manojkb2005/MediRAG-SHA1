from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import AccessStatus, Patient, PatientAccessGrant, User
from app.schemas.schemas import AccessGrantCreate, AccessGrantRead
from app.services.audit_service import write_audit
from app.services.authorization_service import require_admin

router = APIRouter(tags=["access grants"])


@router.post("/api/access-grants", response_model=AccessGrantRead, status_code=status.HTTP_201_CREATED)
def create_grant(payload: AccessGrantCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> PatientAccessGrant:
    require_admin(current_user)
    if db.get(Patient, payload.patient_id) is None or db.get(User, payload.user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient or user not found")
    existing = db.query(PatientAccessGrant).filter_by(patient_id=payload.patient_id, user_id=payload.user_id, purpose=payload.purpose).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Matching access grant already exists")
    grant = PatientAccessGrant(
        patient_id=payload.patient_id,
        user_id=payload.user_id,
        permitted_categories=[category.value for category in payload.permitted_categories],
        purpose=payload.purpose,
        consent_status=payload.consent_status,
        expires_at=payload.expires_at,
    )
    db.add(grant)
    db.flush()
    write_audit(db, user_id=current_user.id, patient_id=grant.patient_id, action="CREATE_ACCESS_GRANT", resource_type="ACCESS_GRANT", resource_id=grant.id, access_status=AccessStatus.ALLOWED)
    db.commit()
    db.refresh(grant)
    return grant


@router.get("/api/access-grants", response_model=list[AccessGrantRead])
def list_grants(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[PatientAccessGrant]:
    require_admin(current_user)
    return db.query(PatientAccessGrant).order_by(PatientAccessGrant.created_at.desc()).all()


@router.patch("/api/access-grants/{grant_id}", response_model=AccessGrantRead)
def update_grant(grant_id: str, payload: AccessGrantCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> PatientAccessGrant:
    require_admin(current_user)
    grant = db.get(PatientAccessGrant, grant_id)
    if grant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Access grant not found")
    grant.permitted_categories = [category.value for category in payload.permitted_categories]
    grant.purpose = payload.purpose
    grant.consent_status = payload.consent_status
    grant.expires_at = payload.expires_at
    write_audit(db, user_id=current_user.id, patient_id=grant.patient_id, action="UPDATE_ACCESS_GRANT", resource_type="ACCESS_GRANT", resource_id=grant.id, access_status=AccessStatus.ALLOWED)
    db.commit()
    db.refresh(grant)
    return grant
