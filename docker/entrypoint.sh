#!/usr/bin/env bash
# Shared entrypoint for the web (gunicorn), celery worker, and celery beat
# containers (see docker-compose.yml). Waits for Postgres before doing
# anything, then only the web container runs migrate/collectstatic — the
# celery containers just exec straight into their command so two containers
# never race on the same migration.
set -e

if [ "$DB_ENGINE" = "django.db.backends.postgresql" ]; then
  echo "Waiting for Postgres at ${DB_HOST}:${DB_PORT}..."
  until python -c "
import os, socket, sys
s = socket.socket()
s.settimeout(1)
try:
    s.connect((os.environ['DB_HOST'], int(os.environ.get('DB_PORT', 5432))))
    s.close()
except OSError:
    sys.exit(1)
"; do
    sleep 1
  done
  echo "Postgres is up."
fi

if [ "$1" = "gunicorn" ]; then
  python manage.py migrate --noinput
  python manage.py collectstatic --noinput
fi

exec "$@"
