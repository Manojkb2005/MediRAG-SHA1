# MediRAG Deployment Guide

## Scope

This guide prepares free deployment only. It does not deploy resources or push code.

## 1. GitHub

- Commit only source, migrations, documentation, and placeholder configuration.
- Never commit `.env`, SQLite databases, uploaded documents, or `storage/vector_index.json`.
- `.gitignore` excludes these generated files.

## 2. Render FastAPI service

Create a Render **Web Service** from the GitHub repository.

- Runtime: Python
- Plan: Free
- Build command: `pip install -r requirements-prod.txt`
- Start command:

```text
python -m alembic upgrade head && python scripts/seed_data.py --password "$DEMO_SEED_PASSWORD" && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

`render.yaml` provides a configuration template, but the service can also be created manually.

## Required backend environment variables

- `JWT_SECRET_KEY`: a random secret of at least 32 characters
- `JWT_ALGORITHM`: `HS256`
- `ACCESS_TOKEN_EXPIRE_MINUTES`: for example `60`
- `DATABASE_URL`: `sqlite:///./medirag.db`
- `APP_ENV`: `production`
- `CORS_ORIGINS`: exact frontend origins, or a comma-separated list
- `LLM_PROVIDER`: `none`
- `DEMO_SEED_PASSWORD`: a temporary development-only synthetic demo password

Optional:

- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `CLOUD_LLM_BASE_URL`
- `CLOUD_LLM_API_KEY`
- `CLOUD_LLM_MODEL`
- `DOCUMENT_STORAGE_ROOT`
- `LOCAL_VECTOR_INDEX_PATH`

Do not configure a paid provider accidentally. The default remains `none`.

## 3. Streamlit Community Cloud

Deploy `frontend/app.py` from the GitHub repository.

Set Streamlit secret:

```toml
MEDIRAG_API_URL = "https://your-medirag-api.onrender.com"
```

The frontend also accepts the environment variable `MEDIRAG_API_URL`. Its local fallback remains `http://127.0.0.1:8000`.

## 4. Synthetic initialization

The startup command runs Alembic and an idempotent synthetic seed script. It does not delete existing records or uploaded files.

The seed password must be supplied manually and must not be committed.

## 5. Free-host storage limitations

Render free web-service storage is ephemeral. Restart or replacement of the instance can lose:

- SQLite database
- Uploaded documents
- Extracted/chunk data in SQLite
- Local JSON vector index
- Generated document files

Do not store real patient information. Restarting the service recreates only synthetic seed data when startup seeding is enabled.

## 6. Verification

Verify backend:

```text
https://your-medirag-api.onrender.com/health
https://your-medirag-api.onrender.com/docs
```

Verify frontend:

- Login with an intentionally provisioned synthetic demo account
- List authorized synthetic patients
- Search synthetic records
- Check no-LLM fallback
- Verify unauthorized access remains denied

## 7. Troubleshooting

- Backend sleeping: wait for the first request and retry.
- CORS: set `CORS_ORIGINS` to the exact Streamlit URL.
- Backend URL: check `MEDIRAG_API_URL` in Streamlit secrets.
- Reset data: a restart may clear synthetic data and re-run startup seeding.
- Database missing: verify migration startup output.
- Uploaded documents missing: expected on ephemeral storage.
