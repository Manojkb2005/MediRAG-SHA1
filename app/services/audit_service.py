from sqlalchemy.orm import Session

from app.models.models import AccessStatus, AuditLog


def write_audit(
    db: Session,
    *,
    user_id: str | None,
    patient_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    purpose: str | None = None,
    access_status: AccessStatus,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        patient_id=patient_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        purpose=purpose,
        access_status=access_status,
    )
    db.add(entry)
    db.flush()
    return entry
