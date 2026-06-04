# =============================================================================
# LingBo Celery Beat — scheduler for periodic tasks
# =============================================================================
# IMPORTANT: only one beat instance per environment (singleton scheduler).
# =============================================================================

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/pyproject.toml backend/uv.lock* backend/requirements.txt* ./
RUN if [ -f "uv.lock" ]; then \
        pip install --upgrade pip && pip install uv && \
        uv pip install --system --no-cache . ; \
    elif [ -f "requirements.txt" ]; then \
        pip install --no-cache-dir -r requirements.txt ; \
    else \
        pip install --no-cache-dir . ; \
    fi

COPY backend/ ./

RUN useradd --create-home --shell /bin/bash --uid 10001 appuser && \
    chown -R appuser:appuser /app
USER appuser

CMD ["celery", "-A", "app.worker.celery_app", "beat", "--loglevel=info"]
