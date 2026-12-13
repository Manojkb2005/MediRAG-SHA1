from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import AccessStatus, RecordCategory, User
from app.schemas.retrieval import RAGQueryRequest
from app.services.audit_service import write_audit
from app.services.query_processing_service import parse_query
from app.services.rag_service import build_authorized_context, no_llm_fallback
from app.services.retrieval_service import hybrid_retrieval

router = APIRouter(tags=["rag"])


@router.post("/api/rag/query")
def rag_query(
    payload: RAGQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    parsed = parse_query(payload.query, payload.patient_reference)
    if payload.category:
        parsed.category = RecordCategory(payload.category)
    if payload.date_from:
        parsed.date_from = payload.date_from
    if payload.date_to:
        parsed.date_to = payload.date_to

    patient, results = hybrid_retrieval(db, current_user, parsed, limit=payload.limit)
    context = build_authorized_context(results)
    fallback = no_llm_fallback(parsed, results)

    write_audit(
        db,
        user_id=current_user.id,
        patient_id=patient.id,
        action="RAG_QUERY",
        resource_type="RAG_RESULT",
        purpose="Natural-language authorized retrieval",
        access_status=AccessStatus.ALLOWED,
    )
    db.commit()
    return {
        "patient_reference": patient.patient_reference,
        "query_type": parsed.kind,
        "answer": fallback["answer"],
        "answer_type": fallback["answer_type"],
        "llm_status": fallback["llm_status"],
        "authorized_context": context,
        "sources": results,
        "warning": "Educational use only. Verify original sources with a qualified healthcare professional.",
    }
