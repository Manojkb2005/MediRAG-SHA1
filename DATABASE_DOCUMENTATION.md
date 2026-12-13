# Database Documentation

## Verified configuration

SQLite is the verified database configuration:

```text
DATABASE_URL=sqlite:///./medirag.db
TEST_DATABASE_URL=sqlite:///./test.db
```

SQLAlchemy 2.x is the ORM. Alembic owns migrations.

## PostgreSQL target

```text
DATABASE_URL=postgresql+psycopg://postgres:<password>@127.0.0.1:5432/medirag
```

PostgreSQL 17 files may exist locally, but no PostgreSQL service or listener was verified. pgvector was not verified.

## Tables

- `users`
- `patients`
- `patient_care_relationships`
- `patient_access_grants`
- `medical_records`
- `documents`
- `document_chunks`
- `audit_logs`
- `summary_history`

## Relationships

- Users can have care relationships with patients.
- Users can receive patient access grants.
- Patients contain medical records and documents.
- Documents contain chunks.
- Audit records refer optionally to users and patients.
- Summary history refers to users and patients.

## Indexes

The initial migration creates unique email and patient-reference indexes, category/date/index indexes, foreign-key indexes, care/access uniqueness constraints, and audit timestamps.

## Migration process

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

Migration state was verified against a clean SQLite database; head is `7d2e9c1`.

Do not downgrade or reset an existing database without explicit approval.

## pgvector

No pgvector table or extension is claimed. The temporary implementation is `storage/vector_index.json` backed by `LocalVectorIndex`.
