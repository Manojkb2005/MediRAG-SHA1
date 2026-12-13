from fastapi import APIRouter, Depends, HTTPException, status
from collections import defaultdict
from time import monotonic
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.models.models import AccessStatus, User, UserRole
from app.schemas.schemas import LoginRequest, TokenResponse, UserCreate, UserRead
from app.services.audit_service import write_audit

router = APIRouter(prefix="/api/auth", tags=["authentication"])

_login_attempts: dict[str, list[float]] = defaultdict(list)


def check_login_rate_limit(email: str) -> None:
    now = monotonic()
    attempts = [timestamp for timestamp in _login_attempts[email] if now - timestamp < 60]
    if len(attempts) >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Try again later.",
        )
    _login_attempts[email] = attempts


def record_failed_login(email: str) -> None:
    now = monotonic()
    attempts = [timestamp for timestamp in _login_attempts[email] if now - timestamp < 60]
    attempts.append(now)
    _login_attempts[email] = attempts


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        check_login_rate_limit(str(payload.email).lower())
    except HTTPException:
        raise
    user = db.query(User).filter_by(email=str(payload.email).lower()).first()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        record_failed_login(str(payload.email).lower())
        write_audit(
            db,
            user_id=user.id if user else None,
            patient_id=None,
            action="LOGIN_FAILED",
            resource_type="AUTH",
            access_status=AccessStatus.DENIED,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    _login_attempts.pop(str(payload.email).lower(), None)

    write_audit(
        db,
        user_id=user.id,
        patient_id=None,
        action="LOGIN",
        resource_type="AUTH",
        access_status=AccessStatus.ALLOWED,
    )
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id, user.role.value))


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    if payload.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator registration is not allowed")
    if db.query(User).filter_by(email=str(payload.email).lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user = User(
        full_name=payload.full_name,
        email=str(payload.email).lower(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    write_audit(
        db,
        user_id=user.id,
        patient_id=None,
        action="REGISTER",
        resource_type="USER",
        resource_id=user.id,
        access_status=AccessStatus.ALLOWED,
    )
    db.commit()
    db.refresh(user)
    return user


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
