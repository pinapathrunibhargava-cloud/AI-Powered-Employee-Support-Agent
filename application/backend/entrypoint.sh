#!/bin/sh
set -e

echo "Waiting for MySQL database readiness..."
python -m db.init_db --wait-only

echo "Running Alembic migrations..."
alembic upgrade head

echo "Running idempotent database initialization and seed..."
python -m db.init_db

echo "Starting FastAPI backend server..."
exec uvicorn main:app --host 0.0.0.0 --port 8000
