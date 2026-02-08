#!/bin/bash
set -e

echo "=== Environment Check ==="
echo "DATABASE_URL is set: $(if [ -n "$DATABASE_URL" ]; then echo 'YES'; else echo 'NO - THIS IS THE PROBLEM!'; fi)"
echo "DATABASE_URL host: $(echo $DATABASE_URL | sed -E 's/.*@([^:\/]+).*/\1/' 2>/dev/null || echo 'N/A')"
echo "PORT: ${PORT:-8000 (default)}"
echo "========================="

if [ -z "$DATABASE_URL" ]; then
    echo "ERROR: DATABASE_URL environment variable is not set!"
    echo "Please configure DATABASE_URL in your Railway service settings."
    exit 1
fi

echo "Running database migrations..."
alembic upgrade head

echo "Seeding initial data (if needed)..."
python seed_data.py || true

echo "Seeding roles and permissions (if needed)..."
python seed_roles_permissions.py || true

echo "Starting application on port ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
