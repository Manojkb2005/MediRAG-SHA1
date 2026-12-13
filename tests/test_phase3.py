from datetime import date

from app.models.models import MedicalRecord, RecordCategory, User
from tests.conftest import auth_headers


def login(client, email: str):
    response = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_query_parser_extracts_patient_category_and_dates():
    from app.services.query_processing_service import parse_query

    parsed = parse_query(
        "Retrieve laboratory reports for patient P1001 between 2025-01-01 and 2025-02-01"
    )
    assert parsed.patient_reference == "P1001"
    assert parsed.category == RecordCategory.LAB_REPORT
    assert parsed.date_from == date(2025, 1, 1)
    assert parsed.date_to == date(2025, 2, 1)
    assert parsed.kind == "RECORD_RETRIEVAL"


def test_rag_query_returns_authorized_source_only(client, db_session, seed_authorized_patient):
    patient = seed_authorized_patient
    doctor = db_session.query(User).filter_by(email="doctor@example.test").first()
    db_session.add(MedicalRecord(
        patient_id=patient.id,
        category=RecordCategory.LAB_REPORT,
        title="Synthetic laboratory report",
        content="Hemoglobin 12.0 g/dL; synthetic educational value.",
        record_date=date(2025, 1, 15),
        created_by=doctor.id,
    ))
    db_session.commit()

    token = login(client, "doctor@example.test")
    response = client.post(
        "/api/rag/query",
        headers=auth_headers(token),
        json={"query": "Retrieve laboratory reports for patient P1001", "patient_reference": "P1001"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["llm_status"] == "NO_LLM_CONFIGURED"
    assert body["answer_type"] == "RETRIEVAL_ONLY"
    assert len(body["sources"]) >= 1
    assert body["sources"][0]["category"] == "LAB_REPORT"
    assert "synthetic educational value" in body["sources"][0]["excerpt"].lower()
    assert "Source 1" in body["authorized_context"]


def test_structured_search_rejects_category_not_permitted_by_grant(client, db_session, seed_authorized_patient):
    patient = seed_authorized_patient
    token = login(client, "doctor@example.test")
    response = client.post(
        "/api/search/structured",
        headers=auth_headers(token),
        json={
            "patient_id": patient.id,
            "category": "INSURANCE",
            "limit": 20,
        },
    )
    assert response.status_code == 403


def test_natural_search_requires_patient_reference(client, seed_users):
    token = login(client, "doctor@example.test")
    response = client.post(
        "/api/search",
        headers=auth_headers(token),
        json={"query": "Retrieve all recent laboratory reports"},
    )
    assert response.status_code == 400
    assert "patient reference" in response.json()["detail"].lower()


def test_rag_ambiguous_category_does_not_leak_unrelated_patient(client, db_session, seed_users):
    token = login(client, "doctor@example.test")
    response = client.post(
        "/api/rag/query",
        headers=auth_headers(token),
        json={"query": "Summarize medical history", "patient_reference": "P9999"},
    )
    assert response.status_code == 404
