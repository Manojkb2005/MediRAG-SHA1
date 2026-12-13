# Phase 1 status

## Implemented

- FastAPI application and health endpoint
- SQLAlchemy 2.x entities and relationships
- Alembic initial migration
- JWT authentication
- Argon2 password hashing
- Role-based and patient-specific authorization
- Patient and medical record APIs
- Access grant APIs
- Audit log APIs
- Administrator account setup script

## Database compatibility

PostgreSQL is the production default through `DATABASE_URL`. SQLite is enabled for isolated Phase 1 tests and migration verification. It is not intended as production storage.
