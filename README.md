# MediRAG

MediRAG is a role-aware healthcare records retrieval and RAG demonstration built with FastAPI, Streamlit, SQLAlchemy, and Alembic.

> **MEDIRAG IS AN EDUCATIONAL DEMONSTRATION. USE SYNTHETIC DATA ONLY. IT IS NOT APPROVED FOR REAL PATIENT RECORDS OR CLINICAL DECISION-MAKING.**

## Features

- JWT authentication and Argon2 password hashing
- Doctor, nurse, pharmacist, insurance provider, and administrator roles
- Patient care relationships and category-specific access grants
- Medical record and document APIs
- PDF, DOCX, and TXT ingestion
- Text chunking and source metadata
- Local JSON vector indexing and hybrid retrieval
- Provider-independent summarization
- Optional Ollama and explicitly configured cloud adapters
- Streamlit dashboard
- Audit logging

## Verified status

- Python: 3.12.10
- Database: SQLite
- Tests: 35 passing
- Ruff: passing
- PostgreSQL: not verified as a running database
- pgvector: not verified
- Ollama: not live-tested
- Cloud LLM: not live-tested

## Architecture

- `app/`: FastAPI application, models, schemas, API routes, and services
- `frontend/`: Streamlit application and API client
- `migrations/`: Alembic migration history
- `scripts/`: administrator and synthetic-data setup scripts
- `storage/`: local document and temporary vector storage
- `tests/`: unit, integration, security, and frontend API tests
- `docs/`: phase and database documentation

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a secret of at least 32 characters in `.env`, then migrate and seed synthetic demo data:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts/seed_data.py --password "<development-only-password>"
```

## Run locally

Backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
$env:MEDIRAG_API_URL="http://127.0.0.1:8000"
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.port 8501
```

## Environment configuration

Copy `.env.example` for local use. Never commit a real `.env` or Streamlit `secrets.toml`.

Important variables:

- `DATABASE_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `CORS_ORIGINS`
- `LLM_PROVIDER`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `CLOUD_LLM_BASE_URL`
- `CLOUD_LLM_API_KEY`
- `CLOUD_LLM_MODEL`

## Tests

```powershell
$env:JWT_SECRET_KEY="test-secret-key-with-at-least-32-characters"
$env:DATABASE_URL="sqlite:///./test.db"
$env:LLM_PROVIDER="none"
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m compileall -q app frontend scripts tests
.\.venv\Scripts\ruff.exe check app frontend scripts tests
```

## Deployment preparation

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) and [DEPLOYMENT_READINESS_REPORT.md](DEPLOYMENT_READINESS_REPORT.md).

Free hosting is ephemeral: SQLite, uploaded documents, and the local JSON vector index may reset on service restart. PostgreSQL and pgvector are not used in the current verified configuration.

## Known limitations

- SQLite is the temporary verified database.
- PostgreSQL and pgvector are unverified.
- MiniLM loading is optional; hash fallback is not semantically equivalent.
- Ollama and cloud providers are optional and unverified.
- Administrators do not receive unrestricted clinical access.
- The application does not produce real clinical decisions.
