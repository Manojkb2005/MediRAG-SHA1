# GitHub Publication Checklist

## Project files reviewed

- FastAPI entry point and health endpoint
- Streamlit entry point and API client
- SQLAlchemy/Alembic database configuration
- Authentication and authorization code
- Document storage and local vector index
- Synthetic data seed script
- `.gitignore`
- Environment templates
- Render and Streamlit deployment configuration
- Test, requirements, and documentation files

## Excluded files

- `.env` and `.env.*`, except `.env.example`
- `.venv/`, `venv/`, and virtual environment variants
- `*.db`, `*.sqlite`, and `*.sqlite3`
- `storage/documents/*`
- `storage/vector_index.json`
- `.streamlit/secrets.toml`
- `.pytest_cache/`, `.ruff_cache/`, `__pycache__/`, and bytecode
- Logs and temporary files
- Private keys and certificate formats

## Security findings

No existing Git repository or tracked-file history was found before initialization. No Git-tracked secrets were found. Database and upload directories exist locally but are ignored and must not be staged.

If a secret was ever committed manually or in a future repository, rotate it before publication and use GitHub secret scanning after repository creation.

## Git status

Git is initialized locally. No files have been staged or committed. No repository was pushed or created on GitHub.

## Test results

- 35 pytest tests passing
- Python compilation passing
- Ruff passing
- Clean SQLite Alembic migration passing
- Backend and frontend health previously verified
- Configurable backend URL test added

## Remaining issues

- PostgreSQL is unverified.
- pgvector is unverified.
- Ollama and cloud providers are unverified.
- Render and Streamlit services do not exist.
- Free hosting storage is ephemeral.
- Local synthetic test uploads are ignored and should not be published.

## Manual private GitHub publication

After review:

```powershell
git status
git diff --stat
git add -A
git diff --cached --stat
git diff --cached --name-only
git commit -m "Initial MediRAG publication"
git branch -M main
git remote add origin https://github.com/<private-account>/<private-repository>.git
git push -u origin main
```

Do not run `git add -A` if `git status` shows a database, `.env`, upload, secret, or unexpected private file.
