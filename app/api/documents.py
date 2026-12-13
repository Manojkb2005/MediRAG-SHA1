from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.models import (
    AccessStatus,
    Document,
    DocumentChunk,
    Patient,
    ProcessingStatus,
    RecordCategory,
    User,
    UserRole,
)
from app.schemas.documents import DocumentRead, DocumentStatusRead
from app.services.audit_service import write_audit
from app.services.authorization_service import require_patient_access
from app.services.document_processing_service import (
    chunk_text,
    extract_text,
    store_upload,
    validate_upload,
)
from app.services.embedding_service import EmbeddingService
from app.services.local_vector_service import LocalVectorIndex

router = APIRouter(tags=["documents"])


def verify_document_upload_permission(db: Session, user: User, patient_id: str) -> None:
    if user.role not in {UserRole.DOCTOR, UserRole.NURSE}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role is not permitted to upload documents")
    category = RecordCategory.LAB_REPORT if user.role == UserRole.DOCTOR else RecordCategory.VITALS
    require_patient_access(db, user, patient_id, category, purpose="Upload permitted clinical document")


def verify_document_access(db: Session, user: User, document: Document) -> None:
    if user.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator lacks clinical document access")
    category = RecordCategory.LAB_REPORT if user.role == UserRole.DOCTOR else RecordCategory.VITALS
    require_patient_access(db, user, document.patient_id, category, purpose="Retrieve uploaded clinical document")


@router.post("/api/patients/{patient_id}/documents", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    patient_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Document:
    if db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    try:
        verify_document_upload_permission(db, current_user, patient_id)
    except HTTPException:
        write_audit(
            db,
            user_id=current_user.id,
            patient_id=patient_id,
            action="UPLOAD_DOCUMENT_DENIED",
            resource_type="DOCUMENT",
            access_status=AccessStatus.DENIED,
        )
        db.commit()
        raise

    settings = get_settings()
    try:
        file.file.seek(0, 2)
        content_length = file.file.tell()
        file.file.seek(0)
    except Exception:
        content_length = file.size or 0
    try:
        file_type, _filename = validate_upload(file.filename or "", content_length, settings.document_max_bytes)
        stored_path, checksum = await store_upload(file, patient_id, settings.document_storage_root)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not store the uploaded document") from exc

    duplicate = db.query(Document).filter_by(
        patient_id=patient_id,
        checksum=checksum,
    ).first()
    if duplicate is not None:
        Path(stored_path).unlink(missing_ok=True)
        write_audit(
            db,
            user_id=current_user.id,
            patient_id=patient_id,
            action="UPLOAD_DOCUMENT_DUPLICATE",
            resource_type="DOCUMENT",
            resource_id=duplicate.id,
            access_status=AccessStatus.DENIED,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A document with this checksum was already uploaded for this patient",
        )

    document = Document(
        patient_id=patient_id,
        filename=Path(file.filename or "document").name,
        file_type=file_type,
        storage_path=str(stored_path),
        checksum=checksum,
        processing_status=ProcessingStatus.PENDING,
        uploaded_by=current_user.id,
    )
    db.add(document)
    db.flush()
    write_audit(
        db,
        user_id=current_user.id,
        patient_id=patient_id,
        action="UPLOAD_DOCUMENT",
        resource_type="DOCUMENT",
        resource_id=document.id,
        purpose="Upload clinical document",
        access_status=AccessStatus.ALLOWED,
    )
    db.commit()

    try:
        process_document(db, document)
    except Exception as exc:
        document.processing_status = ProcessingStatus.FAILED
        document.processing_error = str(exc)
        write_audit(
            db,
            user_id=current_user.id,
            patient_id=patient_id,
            action="PROCESS_DOCUMENT_FAILED",
            resource_type="DOCUMENT",
            resource_id=document.id,
            access_status=AccessStatus.DENIED,
        )
        db.commit()
    db.refresh(document)
    return document


def process_document(db: Session, document: Document) -> None:
    document.processing_status = ProcessingStatus.PROCESSING
    document.processing_error = None
    db.commit()

    pieces = extract_text(Path(document.storage_path))
    chunks = chunk_text(pieces)
    if not chunks:
        raise ValueError("No readable text could be extracted")

    embedding_service = EmbeddingService(get_settings().embedding_model)
    embeddings = embedding_service.embed([chunk["text"] for chunk in chunks])
    vector_index = LocalVectorIndex()
    for index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        metadata = {
            "document_id": document.id,
            "patient_id": document.patient_id,
            "filename": document.filename,
            "page": chunk["page"],
            "section": chunk["section"],
        }
        record = DocumentChunk(
            document_id=document.id,
            patient_id=document.patient_id,
            chunk_index=index,
            chunk_text=str(chunk["text"]),
            embedding=str(embedding),
            metadata_=metadata,
        )
        db.add(record)
        db.flush()
        vector_index.upsert(record.id, embedding, metadata)

    document.processing_status = ProcessingStatus.COMPLETED
    db.commit()


@router.get("/api/patients/{patient_id}/documents", response_model=list[DocumentRead])
def list_documents(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Document]:
    if db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found")
    documents = db.query(Document).filter_by(patient_id=patient_id).order_by(Document.created_at.desc()).all()
    authorized: list[Document] = []
    for document in documents:
        try:
            verify_document_access(db, current_user, document)
        except HTTPException:
            write_audit(
                db,
                user_id=current_user.id,
                patient_id=patient_id,
                action="LIST_DOCUMENT_DENIED",
                resource_type="DOCUMENT",
                resource_id=document.id,
                access_status=AccessStatus.DENIED,
            )
            continue
        authorized.append(document)
    db.commit()
    return authorized


@router.get("/api/documents/{document_id}", response_model=DocumentRead)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    try:
        verify_document_access(db, current_user, document)
    except HTTPException:
        write_audit(
            db,
            user_id=current_user.id,
            patient_id=document.patient_id,
            action="VIEW_DOCUMENT_DENIED",
            resource_type="DOCUMENT",
            resource_id=document.id,
            access_status=AccessStatus.DENIED,
        )
        db.commit()
        raise
    write_audit(
        db,
        user_id=current_user.id,
        patient_id=document.patient_id,
        action="VIEW_DOCUMENT",
        resource_type="DOCUMENT",
        resource_id=document.id,
        access_status=AccessStatus.ALLOWED,
    )
    db.commit()
    return document


@router.get("/api/documents/{document_id}/status", response_model=DocumentStatusRead)
def get_document_status(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DocumentStatusRead:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    verify_document_access(db, current_user, document)
    return DocumentStatusRead(
        id=document.id,
        processing_status=document.processing_status,
        processing_error=document.processing_error,
    )


@router.get("/api/documents/{document_id}/download")
def download_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FileResponse:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    verify_document_access(db, current_user, document)
    path = Path(document.storage_path)
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored document is unavailable")
    write_audit(
        db,
        user_id=current_user.id,
        patient_id=document.patient_id,
        action="DOWNLOAD_DOCUMENT",
        resource_type="DOCUMENT",
        resource_id=document.id,
        access_status=AccessStatus.ALLOWED,
    )
    db.commit()
    return FileResponse(path, filename=document.filename)
