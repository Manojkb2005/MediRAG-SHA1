import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from datetime import date  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.models import (  # noqa: E402
    ConsentStatus,
    MedicalRecord,
    Patient,
    PatientAccessGrant,
    PatientCareRelationship,
    RecordCategory,
    User,
    UserRole,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic MediRAG demonstration data")
    parser.add_argument("--password", required=True, help="Development-only password for every demo account")
    args = parser.parse_args()

    users = [
        ("Administrator Example", "admin.demo@medirag.test", UserRole.ADMIN),
        ("Dr. Alex Fiction", "doctor.demo@medirag.test", UserRole.DOCTOR),
        ("Dr. Morgan Fiction", "doctor2.demo@medirag.test", UserRole.DOCTOR),
        ("Nurse Taylor Fiction", "nurse.demo@medirag.test", UserRole.NURSE),
        ("Nurse Casey Fiction", "nurse2.demo@medirag.test", UserRole.NURSE),
        ("Pharmacist Jamie Fiction", "pharmacist.demo@medirag.test", UserRole.PHARMACIST),
        ("Insurance Riley Fiction", "insurance.demo@medirag.test", UserRole.INSURANCE_PROVIDER),
    ]

    patients = [
        ("P1001", "Fictional Avery Sample", date(1985, 4, 12), "OTHER"),
        ("P1002", "Fictional Jordan Sample", date(1978, 9, 23), "OTHER"),
        ("P1003", "Fictional Casey Sample", date(1992, 1, 8), "OTHER"),
    ]

    with SessionLocal() as db:
        created_users: dict[str, User] = {}
        for name, email, role in users:
            user = db.query(User).filter_by(email=email).first()
            if user is None:
                user = User(
                    full_name=name,
                    email=email,
                    password_hash=hash_password(args.password),
                    role=role,
                    is_active=True,
                )
                db.add(user)
                db.flush()
            else:
                user.password_hash = hash_password(args.password)
                user.is_active = True
            created_users[email] = user

        created_patients: dict[str, Patient] = {}
        for reference, name, dob, gender in patients:
            patient = db.query(Patient).filter_by(patient_reference=reference).first()
            if patient is None:
                patient = Patient(
                    patient_reference=reference,
                    full_name=name,
                    date_of_birth=dob,
                    gender=gender,
                )
                db.add(patient)
                db.flush()
            created_patients[reference] = patient

        doctor = created_users["doctor.demo@medirag.test"]
        nurse = created_users["nurse.demo@medirag.test"]
        pharmacist = created_users["pharmacist.demo@medirag.test"]
        insurance = created_users["insurance.demo@medirag.test"]
        patient = created_patients["P1001"]

        if db.query(PatientCareRelationship).filter_by(
            user_id=doctor.id, patient_id=patient.id
        ).first() is None:
            db.add(PatientCareRelationship(
                user_id=doctor.id,
                patient_id=patient.id,
                relationship_type="PRIMARY_SYNTHETIC_DOCTOR",
                active=True,
            ))
        if db.query(PatientAccessGrant).filter_by(
            user_id=doctor.id, patient_id=patient.id
        ).first() is None:
            db.add(PatientAccessGrant(
                patient_id=patient.id,
                user_id=doctor.id,
                permitted_categories=[
                    category.value for category in RecordCategory
                    if category not in {RecordCategory.INSURANCE, RecordCategory.BILLING}
                ],
                purpose="Synthetic demo care",
                consent_status=ConsentStatus.GRANTED,
            ))
        if db.query(PatientCareRelationship).filter_by(
            user_id=nurse.id, patient_id=patient.id
        ).first() is None:
            db.add(PatientCareRelationship(
                user_id=nurse.id,
                patient_id=patient.id,
                relationship_type="SYNTHETIC_CARE_TEAM",
                active=True,
            ))
        if db.query(PatientAccessGrant).filter_by(
            user_id=nurse.id, patient_id=patient.id
        ).first() is None:
            db.add(PatientAccessGrant(
                patient_id=patient.id,
                user_id=nurse.id,
                permitted_categories=[
                    RecordCategory.VITALS.value,
                    RecordCategory.LAB_REPORT.value,
                    RecordCategory.ALLERGY.value,
                    RecordCategory.PRESCRIPTION.value,
                ],
                purpose="Synthetic nursing care",
                consent_status=ConsentStatus.GRANTED,
            ))

        grantable = [
            (pharmacist, [RecordCategory.PRESCRIPTION.value, RecordCategory.ALLERGY.value]),
            (insurance, [RecordCategory.INSURANCE.value, RecordCategory.BILLING.value]),
        ]
        for user, categories in grantable:
            if db.query(PatientCareRelationship).filter_by(
                user_id=user.id, patient_id=patient.id
            ).first() is None:
                db.add(PatientCareRelationship(
                    user_id=user.id,
                    patient_id=patient.id,
                    relationship_type="SYNTHETIC_PERMITTED_ROLE",
                    active=True,
                ))
            if db.query(PatientAccessGrant).filter_by(
                user_id=user.id, patient_id=patient.id
            ).first() is None:
                db.add(PatientAccessGrant(
                    patient_id=patient.id,
                    user_id=user.id,
                    permitted_categories=categories,
                    purpose="Synthetic limited access",
                    consent_status=ConsentStatus.GRANTED,
                ))

        records = [
            (RecordCategory.MEDICAL_HISTORY, "Synthetic history", "Educational fictional history; no diagnosis is asserted.", date(2025, 1, 10)),
            (RecordCategory.LAB_REPORT, "Synthetic laboratory report", "Hemoglobin 12.0 g/dL; synthetic educational value.", date(2025, 2, 14)),
            (RecordCategory.PRESCRIPTION, "Synthetic prescription record", "Fictional medication record only; no treatment recommendation.", date(2025, 2, 15)),
            (RecordCategory.ALLERGY, "Synthetic allergy record", "Fictional allergy: synthetic pollen; verify original record.", date(2025, 2, 15)),
            (RecordCategory.INSURANCE, "Synthetic insurance record", "Fictional coverage and synthetic billing data.", date(2025, 2, 16)),
        ]
        for category, title, content, record_date in records:
            exists = db.query(MedicalRecord).filter_by(
                patient_id=patient.id,
                category=category,
                title=title,
            ).first()
            if exists is None:
                db.add(MedicalRecord(
                    patient_id=patient.id,
                    category=category,
                    title=title,
                    content=content,
                    record_date=record_date,
                    created_by=doctor.id,
                ))
        db.commit()

    print("Seeded synthetic MediRAG demonstration data.")
    print("Use the password supplied to this command for all demo accounts.")


if __name__ == "__main__":
    main()
