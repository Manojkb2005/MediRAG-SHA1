# Troubleshooting

## Python environment

Use Python 3.12 from the project virtual environment:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pytest -q
```

## PowerShell activation

If script execution is restricted:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

This changes only the current PowerShell process.

## Port already in use

Start the backend or frontend on another port:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.port 8502
```

## Database migration failure

Verify migration order and SQLite URL:

```powershell
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic upgrade head
```

PostgreSQL is not required for the verified fallback.

## JWT authentication errors

Ensure `JWT_SECRET_KEY` is set and at least 32 characters. Missing, malformed, inactive, and expired credentials receive authentication errors.

## Patient access denied

Verify the user, active care relationship, granted consent, expiration, and permitted category. Administrator accounts do not automatically receive clinical access.

## Document upload failure

Use PDF, DOCX, or TXT, keep the file below 10 MB, and ensure the role and grant permit the upload. Check document status and `processing_error`.

## Provider unavailable

With `LLM_PROVIDER=none`, retrieval continues and summaries return no-LLM fallback text. Ollama and cloud providers are only explicitly configured integrations, not verified external availability.

## Test failures

Run with the test environment:

```powershell
$env:JWT_SECRET_KEY="test-secret-key-with-at-least-32-characters"
$env:DATABASE_URL="sqlite:///./test.db"
$env:LLM_PROVIDER="none"
.\.venv\Scripts\python.exe -m pytest -v
```
