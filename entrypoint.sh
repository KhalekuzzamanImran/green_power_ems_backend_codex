#!/bin/sh
set -e

if [ "${DB_ENGINE}" = "postgres" ]; then
  python - <<'PY'
import os
import time
import psycopg

host = os.environ.get("POSTGRES_HOST", "db")
port = int(os.environ.get("POSTGRES_PORT", "5432"))
dbname = os.environ.get("POSTGRES_DB", "green_power_ems")
user = os.environ.get("POSTGRES_USER", "green_power")
password = os.environ.get("POSTGRES_PASSWORD", "green_power")

for attempt in range(30):
    try:
        with psycopg.connect(
            host=host,
            port=port,
            dbname=dbname,
            user=user,
            password=password,
        ):
            break
    except psycopg.OperationalError:
        if attempt == 29:
            raise
        time.sleep(1)
PY
else
  mkdir -p /app/data
  ln -sf /app/data/db.sqlite3 /app/db.sqlite3
fi

python manage.py migrate --noinput

if [ "${DJANGO_COLLECTSTATIC:-true}" = "true" ]; then
  python manage.py collectstatic --noinput
fi

exec "$@"
