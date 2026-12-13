from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import RecordCategory, User
from app.schemas.retrieval import RAGQueryRequest, StructuredSearchRequest
from app.services.retrieval_service import hybrid_retrieval, structured_search
from app.services.query_processing_service import parse_query

router = APIRouter(tags=["search"])


@router.post("/api/search/structured")
def structured(
    payload: StructuredSearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    category = RecordCategory(payload.category) if payload.category else None
    results = structured_search(
        db,
        current_user,
        payload.patient_id,
        category=category,
        date_from=payload.date_from,
        date_to=payload.date_to,
        limit=payload.limit,
    )
    return {"results": results, "count": len(results)}


@router.post("/api/search")
def natural_search(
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
    return {
        "patient_reference": patient.patient_reference,
        "query_type": parsed.kind,
        "results": results,
        "count": len(results),
    }
