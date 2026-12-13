from datetime import date

from app.core.security import verify_password
from app.models.models import AccessStatus, AuditLog, MedicalRecord, Patient, RecordCategory, User
from tests.conftest import auth_headers


def login(client, email: str):
    response = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_protected_endpoint_requires_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_login_and_password_hash(db_session, seed_users):
    admin, doctor, _nurse = seed_users
    assert verify_password("password123", doctor.password_hash)
    assert admin.email == "admin@example.test"


def test_login_returns_jwt_and_me(client, seed_users):
    token = login(client, "doctor@example.test")
    response = client.get("/api/auth/me", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.json()["role"] == "DOCTOR"


def test_admin_can_create_and_list_patients(client, seed_users):
    token = login(client, "admin@example.test")
    response = client.post(
        "/api/patients",
        headers=auth_headers(token),
        json={
            "patient_reference": "P2001",
            "full_name": "Synthetic Demo Patient",
            "date_of_birth": "1990-02-02",
            "gender": "OTHER",
        },
    )
    assert response.status_code == 201
    listed = client.get("/api/patients", headers=auth_headers(token))
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_authorized_patient_records(client, db_session, seed_authorized_patient):
    patient = seed_authorized_patient
    _seed = MedicalRecord(
        patient_id=patient.id,
        category=RecordCategory.MEDICAL_HISTORY,
        title="Synthetic medical history",
        content="This is synthetic educational content.",
        record_date=date(2025, 1, 10),
        created_by=db_session.query(User).filter_by(email="doctor@example.test").first().id,
    )
    db_session.add(_seed)
    db_session.commit()

    token = login(client, "doctor@example.test")
    response = client.get(f"/api/patients/{patient.id}/records", headers=auth_headers(token))
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_unrelated_patient_access_is_denied_and_audited(client, db_session, seed_users):
    admin, doctor, _nurse = seed_users
    unrelated = Patient(patient_reference="P3001", full_name="Unrelated Synthetic Patient", date_of_birth=date(1975, 5, 5), gender="OTHER")
    db_session.add(unrelated)
    db_session.commit()
    token = login(client, "doctor@example.test")
    response = client.get(f"/api/patients/{unrelated.id}", headers=auth_headers(token))
    assert response.status_code == 403

    log = db_session.query(AuditLog).filter_by(action="VIEW_PATIENT_DENIED", patient_id=unrelated.id).first()
    assert log is not None
    assert log.access_status == AccessStatus.DENIED


def test_role_category_and_admin_clinical_access(client, db_session, seed_authorized_patient):
    patient = seed_authorized_patient
    record = MedicalRecord(
        patient_id=patient.id,
        category=RecordCategory.INSURANCE,
        title="Synthetic insurance",
        content="Synthetic educational billing content.",
        record_date=date(2025, 2, 1),
        created_by=db_session.query(User).filter_by(email="admin@example.test").first().id,
    )
    db_session.add(record)
    db_session.commit()

    doctor_token = login(client, "doctor@example.test")
    response = client.get(f"/api/records/{record.id}", headers=auth_headers(doctor_token))
    assert response.status_code == 403

    admin_token = login(client, "admin@example.test")
    response = client.get(f"/api/records/{record.id}", headers=auth_headers(admin_token))
    assert response.status_code == 403
