import os
from datetime import date

os.environ["JWT_SECRET_KEY"] = "test-secret-key-with-at-least-32-characters"
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.models import (
    ConsentStatus,
    Patient,
    PatientAccessGrant,
    PatientCareRelationship,
    RecordCategory,
    User,
    UserRole,
)


@pytest.fixture()
def db_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def db_session(db_engine):
    TestingSession = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    with TestingSession() as session:
        yield session


@pytest.fixture()
def client(db_engine):
    TestingSession = sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_get_db():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def seed_users(db_session):
    admin = User(full_name="Admin Example", email="admin@example.test", password_hash=hash_password("password123"), role=UserRole.ADMIN)
    doctor = User(full_name="Doctor Example", email="doctor@example.test", password_hash=hash_password("password123"), role=UserRole.DOCTOR)
    nurse = User(full_name="Nurse Example", email="nurse@example.test", password_hash=hash_password("password123"), role=UserRole.NURSE)
    db_session.add_all([admin, doctor, nurse])
    db_session.flush()
    return admin, doctor, nurse


@pytest.fixture()
def seed_authorized_patient(db_session, seed_users):
    admin, doctor, nurse = seed_users
    patient = Patient(patient_reference="P1001", full_name="Synthetic Test Patient", date_of_birth=date(1980, 1, 1), gender="OTHER")
    db_session.add(patient)
    db_session.flush()
    relationship = PatientCareRelationship(user_id=doctor.id, patient_id=patient.id, relationship_type="PRIMARY_DOCTOR", active=True)
    grant = PatientAccessGrant(
        patient_id=patient.id,
        user_id=doctor.id,
        permitted_categories=[RecordCategory.MEDICAL_HISTORY.value, RecordCategory.LAB_REPORT.value],
        purpose="Synthetic test care",
        consent_status=ConsentStatus.GRANTED,
    )
    nurse_relationship = PatientCareRelationship(user_id=nurse.id, patient_id=patient.id, relationship_type="CARE_TEAM", active=True)
    nurse_grant = PatientAccessGrant(
        patient_id=patient.id,
        user_id=nurse.id,
        permitted_categories=[RecordCategory.VITALS.value],
        purpose="Synthetic nursing care",
        consent_status=ConsentStatus.GRANTED,
    )
    db_session.add_all([relationship, grant, nurse_relationship, nurse_grant])
    db_session.commit()
    return patient


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
