# Deployment Readiness Report

## Files prepared

- `render.yaml`: Render Web Service template
- `Procfile`: alternative web start command
- `runtime.txt`: Python runtime pin
- `requirements-prod.txt`: backend runtime dependency set
- `.streamlit/secrets.toml.example`: Streamlit backend URL placeholder
- `DEPLOYMENT_GUIDE.md`: manual deployment instructions
- Updated `.env.example`
- Updated frontend backend URL resolution

## Existing files modified

- `app/core/config.py`: added vector index path configuration
- `app/services/local_vector_service.py`: reads configurable vector path
- `frontend/services/api_client.py`: supports environment and Streamlit secrets
- `frontend/app.py`: removes direct environment-only URL construction
- `.gitignore`: excludes SQLite databases and generated files

## Environment variables

Required backend variables:

- `JWT_SECRET_KEY`
- `DATABASE_URL`
- `DEMO_SEED_PASSWORD`
- `CORS_ORIGINS`
- `LLM_PROVIDER`

Recommended/optional variables:

- `APP_ENV`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `DOCUMENT_STORAGE_ROOT`
- `LOCAL_VECTOR_INDEX_PATH`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `CLOUD_LLM_BASE_URL`
- `CLOUD_LLM_API_KEY`
- `CLOUD_LLM_MODEL`

Required frontend secret:

- `MEDIRAG_API_URL`

## Security checks

- `.env` is ignored.
- SQLite databases are ignored.
- Uploaded document files are ignored.
- Vector index file is ignored.
- `.env.example` contains placeholders only.
- JWT and patient authorization behavior remain unchanged.
- No deployment credentials are created or committed.

## Storage limitations

SQLite, uploads, extracted text, and JSON vector data are ephemeral on Render free hosting. PostgreSQL, durable object storage, and pgvector are not introduced.

## Test status
Validated locally:

- 35 pytest tests passed
- Ruff static analysis passed
- Python compilation passed
- Alembic migration passed against a clean SQLite database
- Backend health passed with `0.0.0.0:8010`
- Streamlit health passed with `MEDIRAG_API_URL=http://127.0.0.1:8010`

Cloud services must not be claimed verified.

## Known blockers

- Render account and GitHub repository have not been created by this task.
- Render URL is unknown until the service is manually created.
- Streamlit Cloud URL/secret is unknown until frontend deployment.
- PostgreSQL is not used.
- Ollama/cloud inference is not required and remains unverified.

## Exact manual next steps

1. Review and commit these local files.
2. Push to GitHub.
3. Create the Render Web Service using `render.yaml` or manual settings.
4. Set `JWT_SECRET_KEY`, `DEMO_SEED_PASSWORD`, `CORS_ORIGINS`, and `LLM_PROVIDER`.
5. Wait for migration and synthetic seed startup.
6. Verify `/health` and `/docs`.
7. Create the Streamlit Community Cloud app.
8. Set `MEDIRAG_API_URL` in Streamlit secrets.
9. Verify login and synthetic demo workflows.
