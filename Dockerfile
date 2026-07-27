# Single image, reused by the web (gunicorn), celery worker, and celery beat
# services in docker-compose.yml — they differ only by the command each one
# runs (see docker/entrypoint.sh).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=Brbproject.settings

WORKDIR /app

# libpq-dev/gcc: needed to build psycopg2-binary's C extension on some
# platforms; curl: used by the Docker healthcheck in docker-compose.yml.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/staticfiles /app/media \
    && chmod +x docker/entrypoint.sh \
    && addgroup --system app \
    && adduser --system --ingroup app app \
    && chown -R app:app /app

USER app

ENTRYPOINT ["docker/entrypoint.sh"]
CMD ["gunicorn", "Brbproject.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
