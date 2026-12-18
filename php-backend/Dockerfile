FROM php:8.3-cli-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHON_BIN=/app/.venv/bin/python

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 python3 python3-pip python3-venv \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY php-backend/requirements.txt /tmp/requirements.txt
RUN python3 -m venv /app/.venv \
    && /app/.venv/bin/python -m pip install --no-cache-dir -r /tmp/requirements.txt

COPY php-backend/ /app/php-backend/

RUN php -l /app/php-backend/app.php \
    && php -l /app/php-backend/public/index.php \
    && /app/.venv/bin/python -c "import joblib; joblib.load('/app/php-backend/models/full_pipeline.pkl')"

WORKDIR /app/php-backend
EXPOSE 8000

USER www-data

CMD ["php", "-S", "0.0.0.0:8000", "-t", "/app/php-backend/public", "/app/php-backend/public/index.php"]
