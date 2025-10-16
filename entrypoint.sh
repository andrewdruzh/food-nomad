#!/usr/bin/env sh
set -eu

# ---------- helpers ----------
is_true() {
  # Treat "true", "True", "1", "yes", "on" as true
  case "$(printf '%s' "${1:-}" | tr '[:upper:]' '[:lower:]')" in
    true|1|yes|on) return 0 ;;
    *) return 1 ;;
  esac
}

wait_for_port() {
  host="$1"; port="$2"; interval="${3:-1}"
  echo "Waiting for $host:$port ..."
  while ! nc -z "$host" "$port" >/dev/null 2>&1; do
    sleep "$interval"
  done
  echo "$host:$port is up."
}

# ---------- env defaults ----------
APP_ENV="${APP_ENV:-dev}"                   # dev | test | prod
DATABASE="${DATABASE:-postgres}"
DATABASE_HOST="${DATABASE_HOST:-db}"
DATABASE_PORT="${DATABASE_PORT:-5432}"

DATABASE_MAKEMIGRATIONS="${DATABASE_MAKEMIGRATIONS:-false}"
DATABASE_MIGRATE="${DATABASE_MIGRATE:-false}"
DATABASE_FLUSH="${DATABASE_FLUSH:-false}"
CREATE_SUPERUSER="${CREATE_SUPERUSER:-false}"
POPULATE_REVIEW_ATTRIBUTES="${POPULATE_REVIEW_ATTRIBUTES:-false}"

DISABLE_RECAPTCHA="${DISABLE_RECAPTCHA:-False}"  # default disabled
GOOGLE_APPLICATION_CREDENTIALS="${GOOGLE_APPLICATION_CREDENTIALS:-}"          # override path if you mount secrets

# ---------- GDAL library path (handle multi-arch paths) ----------
# If GDAL_LIBRARY_PATH is not set, try to discover the correct libgdal.so path.
if [ -z "${GDAL_LIBRARY_PATH:-}" ]; then
  GDAL_SO="$(ls /usr/lib/*-linux-gnu/libgdal.so* 2>/dev/null | head -n1 || true)"
  if [ -n "$GDAL_SO" ]; then
    export GDAL_LIBRARY_PATH="$GDAL_SO"
    echo "ENTRYPOINT.SH => Using GDAL_LIBRARY_PATH=$GDAL_LIBRARY_PATH"
  fi
fi

# ---------- optional: Google creds by env ----------
if ! is_true "$DISABLE_RECAPTCHA"; then
  if [ -n "$GOOGLE_APPLICATION_CREDENTIALS" ]; then
    export GOOGLE_APPLICATION_CREDENTIALS="$GOOGLE_APPLICATION_CREDENTIALS"
  fi
  if [ -n "${GOOGLE_APPLICATION_CREDENTIALS:-}" ]; then
    echo "ENTRYPOINT.SH => Using GOOGLE_APPLICATION_CREDENTIALS=$GOOGLE_APPLICATION_CREDENTIALS"
  else
    echo "WARNING: reCAPTCHA enabled but no GOOGLE_APPLICATION_CREDENTIALS file found/mounted." >&2
  fi
fi

# ---------- wait for DB (if postgres) ----------
if [ "$DATABASE" = "postgres" ]; then
  echo "trying to connect to service '$DATABASE_HOST' on port '$DATABASE_PORT'"
  wait_for_port "$DATABASE_HOST" "$DATABASE_PORT" "$( [ "$APP_ENV" = dev ] && echo 0.1 || echo 1 )"
fi

# ---------- per-env behavior ----------
case "$APP_ENV" in
  dev)
    if is_true "$DATABASE_MAKEMIGRATIONS"; then
      python manage.py makemigrations
    fi
    if is_true "$DATABASE_MIGRATE"; then
      echo "Applying db-migrations..."
      python manage.py migrate
    fi
    if is_true "$CREATE_SUPERUSER"; then
      python manage.py createsuperuser \
        --noinput \
        --first_name "${DJANGO_SUPERUSER_FIRSTNAME:-}" \
        --last_name "${DJANGO_SUPERUSER_LASTNAME:-}" \
        --email "${DJANGO_SUPERUSER_EMAIL:-}"
    fi
    if is_true "$POPULATE_REVIEW_ATTRIBUTES"; then
      python manage.py populate_review_attributes
    fi

    # If a command is provided, run it; otherwise start dev server
    if [ "$#" -gt 0 ]; then
      exec "$@"
    else
      exec python manage.py runserver 0.0.0.0:8000
    fi
    ;;

  test)
    python manage.py collectstatic --noinput --clear || true
    if is_true "$DATABASE_MIGRATE"; then
      echo "Migrating..."
      python manage.py migrate
    fi
    if is_true "$CREATE_SUPERUSER"; then
      python manage.py createsuperuser \
        --noinput \
        --first_name "${DJANGO_SUPERUSER_FIRSTNAME:-}" \
        --last_name "${DJANGO_SUPERUSER_LASTNAME:-}" \
        --email "${DJANGO_SUPERUSER_EMAIL:-}"
    fi
    if is_true "$POPULATE_REVIEW_ATTRIBUTES"; then
      python manage.py populate_review_attributes
    fi

    if [ "$#" -gt 0 ]; then
      exec "$@"
    else
      if command -v pytest >/dev/null 2>&1; then
        exec pytest -q
      else
        exec python manage.py test -v 2
      fi
    fi
    ;;

  prod)
    python manage.py collectstatic --noinput --clear
    if is_true "$DATABASE_MIGRATE"; then
      echo "Migrating..."
      python manage.py migrate
    fi

    if [ "$#" -gt 0 ]; then
      exec "$@"
    else
      exec gunicorn project.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers 3 \
        --timeout 60 \
        --access-logfile - --error-logfile -
    fi
    ;;

  *)
    echo "Unknown APP_ENV=$APP_ENV; should be 'dev', 'test' or 'prod'." >&2
    exit 1
    ;;
esac
