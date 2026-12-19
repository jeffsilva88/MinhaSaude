#!/bin/bash
set -eu
export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
export DJANGO_SECRET_KEY="$(openssl rand -hex 48)"
export AUDIT_KEY="$(openssl rand -hex 32)"
export POSTGRES_DB=tester POSTGRES_USER=tester POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=55432
export DJANGO_ALLOWED_HOSTS=localhost DJANGO_SETTINGS_MODULE=config.settings.testing
export COMPOSE_PROJECT_NAME="ms-test-$$"
docker compose -p "$COMPOSE_PROJECT_NAME" -f compose.test.yaml up -d --wait
trap 'docker compose -p "$COMPOSE_PROJECT_NAME" -f compose.test.yaml down' EXIT
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/pytest --reuse-db -q
