# Phase 2 status

## Implemented

- PDF, DOCX, and TXT validation
- 10 MB default upload limit
- UUID-based secure storage under the patient directory
- SHA-256 checksums
- Text cleaning and 1000-character chunking with overlap
- PDF page metadata and DOCX paragraph section metadata
- Lazy sentence-transformer support for `all-MiniLM-L6-v2`
- Deterministic local hash fallback when `sentence-transformers` is unavailable
- Patient-filtered local JSON vector index
- PENDING, PROCESSING, COMPLETED, and FAILED processing states
- Document metadata, status, listing, and authorized download endpoints
- Document upload/retrieval audit logging

## Security behavior

Document uploads are restricted to authorized DOCTOR and NURSE users with an active care relationship and matching granted consent category. Pharmacists, insurance providers, and unrelated users cannot upload or retrieve documents. Administrators do not receive automatic clinical document access.

## Limitations

- The local vector index is temporary and JSON-backed.
- pgvector is not enabled or claimed until PostgreSQL and the vector extension are verified.
- The hash fallback is not semantically equivalent to MiniLM.
