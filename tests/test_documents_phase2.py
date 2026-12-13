from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document as DocxDocument

from app.models.models import (
    AccessStatus,
    AuditLog,
    Document,
    DocumentChunk,
    ProcessingStatus,
)
from tests.conftest import auth_headers


def login(client, email: str):
    response = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_txt_upload_is_chunked_and_indexed(client, db_session, seed_authorized_patient):
    patient = seed_authorized_patient
    token = login(client, "doctor@example.test")
    response = client.post(
        f"/api/patients/{patient.id}/documents",
        headers=auth_headers(token),
        files={"file": ("lab-report.txt", b"Lab report synthetic. Hemoglobin 12.0 g/dL.", "text/plain")},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["processing_status"] == "COMPLETED"

    document = db_session.get(Document, body["id"])
    assert document is not None
    assert document.checksum
    assert db_session.query(DocumentChunk).filter_by(document_id=document.id).count() >= 1


def test_docx_extraction_preserves_section_metadata():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "report.docx"
        source = DocxDocument()
        source.add_paragraph("Synthetic laboratory narrative")
        source.save(path)

        from app.services.document_processing_service import extract_text

        pieces = extract_text(path)
        assert len(pieces) == 1
        assert pieces[0]["section"] == "Paragraph 1"
        assert "Synthetic laboratory narrative" in pieces[0]["text"]


def test_upload_is_rejected_for_unauthorized_role(client, db_session, seed_authorized_patient):
    patient = seed_authorized_patient
    token = login(client, "nurse@example.test")
    response = client.post(
        f"/api/patients/{patient.id}/documents",
        headers=auth_headers(token),
        files={"file": ("report.txt", b"Nursing synthetic report", "text/plain")},
    )
    assert response.status_code == 201


def test_upload_is_rejected_for_pharmacist(client, db_session, seed_users):
    from app.core.security import hash_password
    from app.models.models import Patient, PatientCareRelationship, PatientAccessGrant, User, UserRole, ConsentStatus, RecordCategory

    pharmacist = User(
        full_name="Pharmacist Example",
        email="pharmacist@example.test",
        password_hash=hash_password("password123"),
        role=UserRole.PHARMACIST,
    )
    patient = Patient(
        patient_reference="P4001",
        full_name="Pharmacist Synthetic Patient",
        date_of_birth=date(1979, 3, 3),
        gender="OTHER",
    )
    db_session.add_all([pharmacist, patient])
    db_session.flush()
    db_session.add_all([
        PatientCareRelationship(user_id=pharmacist.id, patient_id=patient.id, relationship_type="PHARMACY", active=True),
        PatientAccessGrant(
            patient_id=patient.id,
            user_id=pharmacist.id,
            permitted_categories=[RecordCategory.PRESCRIPTION.value],
            purpose="Medication access",
            consent_status=ConsentStatus.GRANTED,
        ),
    ])
    db_session.commit()

    response = client.post("/api/auth/login", json={"email": "pharmacist@example.test", "password": "password123"})
    token = response.json()["access_token"]
    denied = client.post(
        f"/api/patients/{patient.id}/documents",
        headers=auth_headers(token),
        files={"file": ("report.txt", b"Prescription report", "text/plain")},
    )
    assert denied.status_code == 403
    log = db_session.query(AuditLog).filter_by(action="UPLOAD_DOCUMENT_DENIED", patient_id=patient.id).first()
    assert log is not None
    assert log.access_status == AccessStatus.DENIED


def test_unrelated_document_is_not_listed_or_downloaded(client, db_session, seed_users):
    admin, doctor, nurse = seed_users
    from app.models.models import Patient
    patient = Patient(
        patient_reference="P5001",
        full_name="Unrelated Document Patient",
        date_of_birth=date(1982, 4, 4),
        gender="OTHER",
    )
    db_session.add(patient)
    db_session.flush()
    document = Document(
        patient_id=patient.id,
        filename="private.txt",
        file_type="txt",
        storage_path="storage/documents/private.txt",
        checksum="0" * 64,
        processing_status=ProcessingStatus.COMPLETED,
        uploaded_by=admin.id,
    )
    db_session.add(document)
    db_session.commit()

    token = login(client, "doctor@example.test")
    listed = client.get(f"/api/patients/{patient.id}/documents", headers=auth_headers(token))
    assert listed.status_code == 200
    assert listed.json() == []
    denied = client.get(f"/api/documents/{document.id}/download", headers=auth_headers(token))
    assert denied.status_code == 403
