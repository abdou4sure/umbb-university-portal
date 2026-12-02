#!/usr/bin/env sh
set -eu

echo "Applying database migrations..."
attempt=1
max_attempts=15
until flask db upgrade; do
    if [ "$attempt" -ge "$max_attempts" ]; then
        echo "Database migration failed after ${max_attempts} attempts."
        exit 1
    fi
    echo "Database not ready yet (attempt ${attempt}/${max_attempts}); retrying in 2s..."
    attempt=$((attempt + 1))
    sleep 2
done

echo "Bootstrapping initial administrator (if configured and none exists)..."
flask bootstrap-admin

if [ "${SEED_DEMO:-false}" = "true" ]; then
    echo "Seeding demonstration UMBB data..."
    flask seed-demo
fi

echo "Starting Gunicorn on port ${PORT:-8000}..."
exec gunicorn --bind "0.0.0.0:${PORT:-8000}" --workers 2 --threads 2 --access-logfile - --error-logfile - run:app
