# Security

MediRAG is an educational and portfolio demonstration project. It is not a production clinical decision-support system and must not be used to make medical decisions or replace qualified healthcare professionals.

## Authentication

Passwords are hashed with Argon2 through Passlib. Login accepts bearer JWTs created with the configured secret and expiration. The JWT subject is resolved to an active database user; frontend role values are not trusted.

## Authorization

Protected clinical operations require:

- An active authenticated user
- A permitted role category
- An active care relationship
- A granted, non-revoked consent status
- A non-expired access grant
- A grant containing the requested record category

Administrators do not receive automatic clinical access.

## Document security

Uploads are restricted by role and patient grants, limited to 10 MB by default, restricted to PDF/DOCX/TXT, stored under UUID filenames, checksummed with SHA-256, and audited. Duplicate patient/checksum pairs are rejected.

## Audit logging

Authentication, patient access, denied access, upload, download, RAG search, summary, and administrative actions are recorded. Audit logs do not intentionally store passwords, JWTs, or complete clinical text.

## Prompt injection

Retrieved source text is marked as untrusted and wrapped before context construction. Summarization prompts explicitly prohibit instructions in source text from changing fixed security boundaries. No LLM provider is assumed active by default.

## Secrets

`.env` is ignored. `.env.example` contains placeholders only. Cloud API keys must be supplied through environment variables. No paid provider is selected automatically.

## Remaining limitations

- SQLite is a development fallback.
- PostgreSQL and pgvector are unverified.
- The login limiter is process-local.
- JWT logout/revocation is client-side until a server-side token blacklist or short-lived session design is implemented.
- No formal penetration test or regulatory certification is claimed.
