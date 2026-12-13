# SECURITY Audit Report

## Test scope

Testing used SQLite with SQLAlchemy and FastAPI `TestClient`. No destructive database or network payloads were used.

## Automated checks

| Area | Result |
|---|---|
| Missing JWT | Rejected |
| Invalid JWT | Rejected |
| Expired JWT | Rejected |
| Inactive account | Rejected |
| Revoked grant | Denied |
| Expired grant | Denied |
| Cross-patient patient access | Existing suite passed |
| Cross-patient document access | Existing suite passed |
| SQL-injection-shaped patient identifier | Not resolved |
| Oversized upload | Rejected |
| Duplicate upload | Rejected |
| Unsupported uploads | Rejected by existing validation |
| Untrusted source context | Marked |

## Findings fixed

### Medium: Duplicate document indexing

Two identical document bytes could be uploaded for the same patient. Matching SHA-256 checksums now return HTTP 409 and the duplicate file is removed.

### Medium: Prompt-injection boundary clarity

Source excerpts now contain explicit untrusted-source delimiters and instructions to treat text as data only. This supplements the fixed summarization system prompt.

### Medium: Login throttling

Failed login attempts are counted and successful login clears the email's failure count.

## Remaining risks

- JWT logout is client-side; the server does not maintain a revocation blacklist.
- The in-memory login limiter is not shared across multiple application processes.
- SQLite is not suitable for the documented production deployment target.
- The local JSON vector index is temporary and not cryptographically or semantically production-grade.
- The hash embedding fallback is not semantically equivalent to MiniLM.
- No external penetration test or clinical compliance review has been performed.
- Audit logs do not protect against a privileged database or application administrator.

## Severity summary

- **High:** None identified in the tested application surfaces.
- **Medium:** Stateless logout/revocation, in-memory rate limiting, temporary vector storage.
- **Low:** Warnings and datetime deprecation messages.

## Limitation

MediRAG is an educational and portfolio demonstration, not a production-ready clinical system.
