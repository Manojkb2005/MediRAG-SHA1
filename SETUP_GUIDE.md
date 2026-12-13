# Windows Setup Guide

## Requirements

- Windows
- Python 3.11 or newer; Python 3.12 is currently verified
- SQLite, provided by Python
- PostgreSQL only as a future target

## Setup

```powershell
cd C:\Users\manoj\OneDrive\Desktop\MediRAG
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a JWT secret of at least 32 characters in `.env`.

## Initialize SQLite

```powershell
$env:DATABASE_URL="sqlite:///./medirag.db"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts/seed_data.py --password "<development-password>"
```

## Start services

Backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Frontend:

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.port 8501
```

Verify:

- API: `http://localhost:8000/health`
- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Streamlit: `http://localhost:8501`
- Streamlit health: `http://localhost:8501/_stcore/health`
