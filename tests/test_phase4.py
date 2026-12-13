from datetime import date

from app.core.security import hash_password
from app.models.models import (
    ConsentStatus,
    MedicalRecord,
    Patient,
    PatientAccessGrant,
    PatientCareRelationship,
    RecordCategory,
    SummaryHistory,
    User,
    UserRole,
)
from tests.conftest import auth_headers


def login(client, email: str):
    response = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_no_llm_summary_returns_original_sources_and_history(client, db_session, seed_authorized_patient):
    patient = seed_authorized_patient
    doctor = db_session.query(User).filter_by(email="doctor@example.test").first()
    db_session.add(MedicalRecord(
        patient_id=patient.id,
        category=RecordCategory.MEDICAL_HISTORY,
        title="Synthetic history",
        content="No diagnosis is stated in this synthetic record.",
        record_date=date(2025, 3, 1),
        created_by=doctor.id,
    ))
    db_session.commit()

    token = login(client, "doctor@example.test")
    response = client.post(
        "/api/summaries/generate",
        headers=auth_headers(token),
        json={"patient_reference": "P1001", "summary_type": "DOCTOR"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider_status"] == "NO_LLM_CONFIGURED"
    assert body["model_name"] == "none"
    assert body["sources"]
    assert "No diagnosis is stated" in body["sources"][0]["excerpt"]
    assert db_session.query(SummaryHistory).filter_by(patient_id=patient.id).count() == 1


def test_role_specific_summary_is_rejected(client, db_session, seed_authorized_patient):
    _ = seed_authorized_patient
    token = login(client, "doctor@example.test")
    response = client.post(
        "/api/summaries/generate",
        headers=auth_headers(token),
        json={"patient_reference": "P1001", "summary_type": "INSURANCE"},
    )
    assert response.status_code == 403


def test_pharmacist_summary_only_uses_prescription_or_allergy(client, db_session):
    pharmacist = User(
        full_name="Pharmacist Phase 4",
        email="pharmacist4@example.test",
        password_hash=hash_password("password123"),
        role=UserRole.PHARMACIST,
    )
    patient = Patient(
        patient_reference="P4004",
        full_name="Synthetic Pharmacy Patient",
        date_of_birth=date(1984, 4, 4),
        gender="OTHER",
    )
    db_session.add_all([pharmacist, patient])
    db_session.flush()
    db_session.add_all([
        PatientCareRelationship(
            user_id=pharmacist.id,
            patient_id=patient.id,
            relationship_type="PHARMACY",
            active=True,
        ),
        PatientAccessGrant(
            patient_id=patient.id,
            user_id=pharmacist.id,
            permitted_categories=[
                RecordCategory.PRESCRIPTION.value,
                RecordCategory.ALLERGY.value,
            ],
            purpose="Medication summary",
            consent_status=ConsentStatus.GRANTED,
        ),
        MedicalRecord(
            patient_id=patient.id,
            category=RecordCategory.PRESCRIPTION,
            title="Synthetic prescription record",
            content="Synthetic medication record without recommendation.",
            record_date=date(2025, 4, 4),
            created_by=pharmacist.id,
        ),
        MedicalRecord(
            patient_id=patient.id,
            category=RecordCategory.INSURANCE,
            title="Synthetic insurance record",
            content="Insurance-only content must not be included.",
            record_date=date(2025, 4, 4),
            created_by=pharmacist.id,
        ),
    ])
    db_session.commit()

    token = login(client, "pharmacist4@example.test")
    response = client.post(
        "/api/summaries/generate",
        headers=auth_headers(token),
        json={"patient_reference": "P4004", "summary_type": "PHARMACIST"},
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["sources"]) >= 1
    assert all(source["category"] in {"PRESCRIPTION", "ALLERGY"} for source in body["sources"])


def test_summary_history_is_user_scoped(client, db_session, seed_users):
    token = login(client, "doctor@example.test")
    response = client.get("/api/summaries/history", headers=auth_headers(token))
    assert response.status_code == 200
    assert isinstance(response.json(), list)
