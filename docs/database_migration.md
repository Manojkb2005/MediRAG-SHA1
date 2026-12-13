# Database migration: SQLite to PostgreSQL

PostgreSQL is not claimed as active unless a server and database connection are verified.

## 1. Verify PostgreSQL

Confirm all of these before migration:

- PostgreSQL binaries are available.
- The PostgreSQL Windows service is running.
- `psql` is on `PATH` or use its full installation path.
- `pg_isready` succeeds.
- A direct `psql` connection succeeds.

Example:

```powershell
& 'C:\Program Files\PostgreSQL\17\bin\pg_isready.exe' -h 127.0.0.1 -p 5432
& 'C:\Program Files\PostgreSQL\17\bin\psql.exe' -h 127.0.0.1 -p 5432 -U postgres -d postgres -c 'SELECT 1;'
```

## 2. Configure PostgreSQL

Create a database and set `.env`:

```text
DATABASE_URL=postgresql+psycopg://postgres:<password>@127.0.0.1:5432/medirag
JWT_SECRET_KEY=<at-least-32-random-characters>
```

Run migrations:

```powershell
alembic upgrade head
```

## 3. Data migration

Before moving synthetic Phase 1 data, export the SQLite data into application-controlled fixtures or use a PostgreSQL-compatible migration tool. Do not copy SQLite files directly into PostgreSQL.

Validate:

- User and patient counts.
- Foreign-key integrity.
- Unique patient references and emails.
- Access grants and care relationships.
- Audit log ownership references.

## pgvector

Do not enable pgvector until the PostgreSQL server is running and `CREATE EXTENSION vector;` succeeds. Until then, the temporary `LocalVectorIndex` stores embeddings as JSON and performs patient-filtered cosine similarity locally.
