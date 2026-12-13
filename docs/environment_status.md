# Phase 1 environment status

## PostgreSQL inspection

The environment currently has:

- PostgreSQL 17 files under `C:\Program Files\PostgreSQL\17`.
- No PostgreSQL-related Windows service detected.
- No `psql` command detected on `PATH`; direct binary access exists.
- No listener/response at `127.0.0.1:5432`.
- A direct `psql` connection attempt failed with connection refused.

Therefore, PostgreSQL is not installed as a running service or database connection is not available. The application may not claim that PostgreSQL or pgvector is active.

## Development fallback

The default `DATABASE_URL` uses SQLite. SQLAlchemy models and migrations remain PostgreSQL-compatible. The local vector adapter is a JSON-backed, patient-filtered cosine-similarity implementation for temporary development only.
