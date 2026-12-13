import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.models import AccessStatus, AuditLog, User, UserRole  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a development MediRAG administrator")
    parser.add_argument("--name", default="MediRAG Administrator")
    parser.add_argument("--email", default="admin@medirag.test")
    parser.add_argument("--password", required=True)
    args = parser.parse_args()

    with SessionLocal() as db:
        existing = db.query(User).filter_by(email=args.email.lower()).first()
        if existing:
            raise SystemExit("An account with that email already exists")
        user = User(
            full_name=args.name,
            email=args.email.lower(),
            password_hash=hash_password(args.password),
            role=UserRole.ADMIN,
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(AuditLog(
            user_id=user.id,
            patient_id=None,
            action="CREATE_ADMIN",
            resource_type="USER",
            resource_id=user.id,
            purpose="Initial administrator setup",
            access_status=AccessStatus.ALLOWED,
        ))
        db.commit()
        print(f"Created administrator {args.email}")


if __name__ == "__main__":
    main()
