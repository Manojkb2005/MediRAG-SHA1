from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import AccessStatus, RecordCategory, SummaryHistory, User, UserRole
from app.schemas.summaries import SummaryGenerateRequest, SummaryHistoryRead
from app.services.audit_service import write_audit
from app.services.query_processing_service import parse_query
from app.services.rag_service import build_authorized_context
from app.services.retrieval_service import hybrid_retrieval
from app.services.summarization_service import SummarizationService

router = APIRouter(tags=["summaries"])


ROLE_SUMMARY_TYPES = {
    UserRole.ADMIN: set(),
    UserRole.DOCTOR: {"GENERAL", "DOCTOR"},
    UserRole.NURSE: {"GENERAL", "NURSE"},
    UserRole.PHARMACIST: {"GENERAL", "PHARMACIST"},
    UserRole.INSURANCE_PROVIDER: {"INSURANCE"},
}


@router.post("/api/summaries/generate")
def generate_summary(
    payload: SummaryGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    if payload.summary_type not in ROLE_SUMMARY_TYPES.get(current_user.role, set()):
        write_audit(
            db,
            user_id=current_user.id,
            patient_id=None,
            action="GENERATE_SUMMARY_DENIED",
            resource_type="SUMMARY",
            purpose="Role summary authorization",
            access_status=AccessStatus.DENIED,
        )
        db.commit()
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Summary type is not permitted for this role")

    parsed = parse_query(
        f"Summarize the available {payload.category or ''} medical history for patient {payload.patient_reference}",
        payload.patient_reference,
    )
    if payload.category:
        parsed.category = RecordCategory(payload.category)
    else:
        parsed.category = None
    if payload.date_from:
        parsed.date_from = payload.date_from.date()
    if payload.date_to:
        parsed.date_to = payload.date_to.date()

    patient, sources = hybrid_retrieval(db, current_user, parsed, limit=payload.limit)
    authorized_context = build_authorized_context(sources)
    result = SummarizationService().summarize(
        payload.summary_type,
        authorized_context,
        len(sources),
    )
    source_references = [
        {
            "source_type": source["source_type"],
            "source_id": source["source_id"],
            "category": source["category"],
            "record_date": source["record_date"],
            "title": source["title"],
            "page": source.get("page"),
            "section": source.get("section"),
        }
        for source in sources
    ]
    history = SummaryHistory(
        user_id=current_user.id,
        patient_id=patient.id,
        summary_type=payload.summary_type,
        source_references=source_references,
        generated_summary=result.text,
        model_name=result.model_name,
    )
    db.add(history)
    write_audit(
        db,
        user_id=current_user.id,
        patient_id=patient.id,
        action="GENERATE_SUMMARY",
        resource_type="SUMMARY",
        resource_id=history.id,
        purpose="Authorized role-specific summary",
        access_status=AccessStatus.ALLOWED,
    )
    db.commit()
    db.refresh(history)
    return {
        "patient_reference": patient.patient_reference,
        "summary_type": payload.summary_type,
        "generated_summary": result.text,
        "model_name": result.model_name,
        "provider_status": result.provider,
        "sources": sources,
        "source_references": source_references,
        "warning": "AI-generated educational summary. Verify original sources with a qualified healthcare professional.",
    }


@router.get("/api/summaries/history", response_model=list[SummaryHistoryRead])
def summary_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[SummaryHistory]:
    return db.query(SummaryHistory).filter_by(user_id=current_user.id).order_by(SummaryHistory.created_at.desc()).limit(500).all()
