from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import AuditLog, User
from app.schemas.schemas import AuditLogRead
from app.services.authorization_service import require_admin

router = APIRouter(prefix="/api/audit-logs", tags=["audit"])


@router.get("", response_model=list[AuditLogRead])
def list_audit_logs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[AuditLog]:
    require_admin(current_user)
    return db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(500).all()
