web: python -m alembic upgrade head && python scripts/seed_data.py --password "$DEMO_SEED_PASSWORD" && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
