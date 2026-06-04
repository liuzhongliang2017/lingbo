# =============================================================================
# LingBo Backend — FastAPI
# =============================================================================
# Multi-stage build:
#   - dev:    runs uvicorn --reload, mounts source as volume
#   - prod:   runs uvicorn with multiple workers, no reload
# =============================================================================

# -----------------------------------------------------------------------------
# Base: Python 3.12 slim with system deps
# -----------------------------------------------------------------------------
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        ca-certificates \
        libpq-dev \
        ffmpeg \
        # For healthcheck
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first for layer caching
COPY backend/pyproject.toml backend/uv.lock* backend/requirements.txt* ./

# Prefer uv if lockfile exists, else pip
RUN if [ -f "uv.lock" ] && command -v uv >/dev/null 2>&1; then \
        pip install --upgrade pip && pip install uv && \
        uv pip install --system --no-cache . ; \
    elif [ -f "requirements.txt" ]; then \
        pip install --no-cache-dir -r requirements.txt ; \
    else \
        pip install --no-cache-dir . ; \
    fi

# Copy application code
COPY backend/ ./

# Create non-root user
RUN useradd --create-home --shell /bin/bash --uid 10001 appuser && \
    mkdir -p /app/uploads /app/logs && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# Healthcheck for compose
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

# -----------------------------------------------------------------------------
# Dev: live reload
# -----------------------------------------------------------------------------
FROM base AS dev

ENV ENVIRONMENT=development \
    LOG_LEVEL=debug

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/app/app"]

# -----------------------------------------------------------------------------
# Prod: multi-worker uvicorn
# -----------------------------------------------------------------------------
FROM base AS prod

ENV ENVIRONMENT=production \
    LOG_LEVEL=info

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers"]
