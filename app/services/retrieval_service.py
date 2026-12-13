from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.models import (
    Document,
    DocumentChunk,
    MedicalRecord,
    Patient,
    ProcessingStatus,
    RecordCategory,
    User,
)
from app.services.authorization_service import require_patient_access
from app.services.embedding_service import EmbeddingService
from app.services.local_vector_service import LocalVectorIndex
from app.services.query_processing_service import ParsedQuery


def _resolve_patient(db: Session, parsed: ParsedQuery) -> Patient:
    if parsed.patient_reference is None:
        raise HTTPException(status_code=400, detail="A patient reference is required")
    patient = db.query(Patient).filter_by(patient_reference=parsed.patient_reference).first()
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


def structured_search(
    db: Session,
    user: User,
    patient_id: str,
    category: RecordCategory | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 20,
) -> list[dict[str, object]]:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    query = db.query(MedicalRecord).filter(MedicalRecord.patient_id == patient_id)
    if category is not None:
        try:
            require_patient_access(db, user, patient_id, category, purpose="Structured record retrieval")
        except HTTPException:
            raise
        query = query.filter(MedicalRecord.category == category)
    else:
        records = query.order_by(MedicalRecord.record_date.desc()).limit(limit).all()
        authorized: list[MedicalRecord] = []
        for record in records:
            try:
                require_patient_access(db, user, patient_id, record.category, purpose="Structured record retrieval")
            except HTTPException:
                continue
            authorized.append(record)
        records = authorized[:limit]
        return [_record_result(record) for record in records]

    if date_from is not None:
        query = query.filter(MedicalRecord.record_date >= date_from)
    if date_to is not None:
        query = query.filter(MedicalRecord.record_date <= date_to)
    records = query.order_by(MedicalRecord.record_date.desc()).limit(limit).all()
    return [_record_result(record) for record in records]


def _record_result(record: MedicalRecord) -> dict[str, object]:
    return {
        "source_type": "MEDICAL_RECORD",
        "source_id": record.id,
        "category": record.category.value,
        "title": record.title,
        "record_date": record.record_date.isoformat(),
        "excerpt": record.content,
        "page": None,
        "section": None,
        "score": 1.0,
    }


def hybrid_retrieval(
    db: Session,
    user: User,
    parsed: ParsedQuery,
    limit: int = 10,
) -> tuple[Patient, list[dict[str, object]]]:
    patient = _resolve_patient(db, parsed)
    results: list[dict[str, object]] = []

    record_query = db.query(MedicalRecord).filter(MedicalRecord.patient_id == patient.id)
    if parsed.category is not None:
        record_query = record_query.filter(MedicalRecord.category == parsed.category)
    if parsed.date_from is not None:
        record_query = record_query.filter(MedicalRecord.record_date >= parsed.date_from)
    if parsed.date_to is not None:
        record_query = record_query.filter(MedicalRecord.record_date <= parsed.date_to)

    record_candidates = record_query.order_by(MedicalRecord.record_date.desc()).limit(limit * 3).all()
    for record in record_candidates:
        try:
            require_patient_access(db, user, patient.id, record.category, purpose="Authorized hybrid retrieval")
        except HTTPException:
            continue
        haystack = f"{record.title}\n{record.content}".lower()
        keyword_matches = sum(1 for term in parsed.terms if term in haystack)
        semantic_hint = 0.15 if any(term in haystack for term in parsed.terms) else 0.0
        recency_hint = 0.1 if record.record_date >= date.today().replace(month=1, day=1) else 0.0
        score = 0.55 * keyword_matches + semantic_hint + recency_hint
        results.append({**_record_result(record), "score": round(score, 4)})

    chunk_query = db.query(DocumentChunk).join(
        Document,
        DocumentChunk.document_id == Document.id,
    ).filter(
        DocumentChunk.patient_id == patient.id,
        Document.processing_status == ProcessingStatus.COMPLETED,
    )
    chunk_candidates = chunk_query.limit(limit * 3).all()

    query_text = " ".join(parsed.terms) or "medical record"
    embeddings = EmbeddingService().embed([query_text])
    vector_index = LocalVectorIndex()
    vector_matches = vector_index.search(
        embeddings[0],
        patient_id=patient.id,
        limit=limit * 3,
    )
    vector_by_chunk = {
        str(match["chunk_id"]): float(match["score"])
        for match in vector_matches
    }

    for chunk in chunk_candidates:
        if chunk.id not in vector_by_chunk:
            continue
        document = db.get(Document, chunk.document_id)
        if document is None:
            continue
        document_category = RecordCategory.LAB_REPORT if user.role.value == "DOCTOR" else RecordCategory.VITALS
        try:
            require_patient_access(db, user, patient.id, document_category, purpose="Authorized document retrieval")
        except HTTPException:
            continue
        haystack = chunk.chunk_text.lower()
        keyword_matches = sum(1 for term in parsed.terms if term in haystack)
        metadata = chunk.metadata_ or {}
        score = 0.65 * float(vector_by_chunk[chunk.id]) + 0.35 * keyword_matches
        results.append({
            "source_type": "DOCUMENT_CHUNK",
            "source_id": chunk.id,
            "document_id": chunk.document_id,
            "category": document_category.value,
            "title": document.filename,
            "record_date": document.created_at.date().isoformat(),
            "excerpt": chunk.chunk_text,
            "page": metadata.get("page"),
            "section": metadata.get("section"),
            "score": round(score, 4),
        })

    results.sort(key=lambda item: float(item["score"]), reverse=True)
    return patient, results[:limit]
