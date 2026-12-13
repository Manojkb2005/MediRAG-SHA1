# PHASE6 Audit Report

## Workspace architecture

- Backend: FastAPI with modular routers, SQLAlchemy models, Pydantic schemas, and service modules.
- Frontend: Streamlit API client and single-page role-aware workspace.
- Database: SQLite is the verified development database; PostgreSQL remains a target configuration.
- Migrations: Alembic with two migrations.
- Storage: UUID-named files under `storage/documents`.
- Vector fallback: JSON-backed local cosine-similarity index.
- AI: provider-independent summarization service with Ollama, explicit cloud, and no-LLM fallback.

## Implemented functionality

Phases 1–5 include authentication, JWT, Argon2, RBAC, patient grants, care relationships, audit logs, document processing, local retrieval, source attribution, role-specific summaries, and Streamlit UI.

## Test coverage

The baseline suite contained 24 tests. Phase 6 added security tests for JWT expiry, inactive accounts, revoked/expired grants, SQL-injection-shaped identifiers, malformed and oversized inputs, duplicate uploads, and prompt-injection context labeling. The final suite contains 34 tests.

## Database status

SQLite is verified. PostgreSQL 17 binaries exist in the environment, but no PostgreSQL service or listener was verified and port 5432 did not respond. pgvector is not claimed.

## Migration status

Alembic migrations:

1. `de4fff6d6ea7_create_phase_one_schema`
2. `7d2e9c1_phase2_documents`

Both migrate successfully against a clean SQLite test database.

## Security implementation

- JWT bearer authentication
- Argon2 password hashing
- Role checks
- Active care relationships
- Granted, non-expired patient access grants
- Category permissions
- Document checksum and UUID storage
- Audit logs
- Login failure throttling
- Prompt-injection source wrapping

## Documentation status

Phase-specific reports exist under `docs/`. Phase 6 adds complete setup, database, API, security, integration, synthetic dataset, and troubleshooting documentation.

## Identified issues and fixes

- Login throttling initially counted successful test calls incorrectly. It was corrected to throttle failed credentials only.
- Duplicate document uploads were not rejected. The upload pipeline now detects matching SHA-256 checksums per patient.
- Source text was not explicitly marked untrusted. RAG and summary context construction now wraps source excerpts as untrusted data.
- Scripts that use direct `python scripts/...` execution now insert the project root into `sys.path`.

## Remaining requirements

- PostgreSQL and pgvector verification
- Actual Ollama/cloud inference verification
- Expanded PDF and corrupt-file integration coverage
- Persistent logout/token revocation if JWT deployment requires immediate revocation
