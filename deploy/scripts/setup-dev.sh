#!/usr/bin/env bash
# =============================================================================
# LingBo — local development environment setup
# =============================================================================
# Usage:
#   ./scripts/setup-dev.sh
#
# Idempotent: safe to re-run.
# Prereqs: Docker Engine >= 24 with compose v2.
# =============================================================================
set -euo pipefail

# Always run from the deploy directory so relative paths resolve
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

# Pretty printing
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { printf "${GREEN}[setup-dev]${NC} %s\n" "$*"; }
warn()  { printf "${YELLOW}[setup-dev]${NC} %s\n" "$*"; }
err()   { printf "${RED}[setup-dev]${NC} %s\n" "$*" >&2; }

# -----------------------------------------------------------------------------
# 1) Prereq checks
# -----------------------------------------------------------------------------
info "Checking prerequisites..."

command -v docker >/dev/null 2>&1 || { err "docker not installed. Get it: https://docs.docker.com/engine/install/"; exit 1; }
docker compose version >/dev/null 2>&1 || { err "docker compose v2 plugin missing."; exit 1; }

DOCKER_VERSION=$(docker version --format '{{.Server.Version}}' 2>/dev/null || echo "0.0.0")
info "Docker ${DOCKER_VERSION} detected."

# -----------------------------------------------------------------------------
# 2) Create .env from example if missing
# -----------------------------------------------------------------------------
if [[ ! -f .env ]]; then
    info "Creating .env from .env.example"
    cp .env.example .env
    warn "Generated DEV passwords in .env — DO NOT use these in production."
else
    info ".env already exists, leaving it alone."
fi

# -----------------------------------------------------------------------------
# 3) Generate self-signed certs for local nginx (so the HTTPS path works)
# -----------------------------------------------------------------------------
mkdir -p nginx/certs
if [[ ! -f nginx/certs/fullchain.pem || ! -f nginx/certs/privkey.pem ]]; then
    info "Generating self-signed TLS cert for localhost..."
    openssl req -x509 -nodes -newkey rsa:2048 \
        -keyout nginx/certs/privkey.pem \
        -out    nginx/certs/fullchain.pem \
        -days   365 \
        -subj   "/CN=localhost" \
        -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
        2>/dev/null
    info "Certs written to nginx/certs/"
else
    info "Self-signed cert already present, skipping."
fi

# -----------------------------------------------------------------------------
# 4) Build + start
# -----------------------------------------------------------------------------
info "Building images (this can take a few minutes on first run)..."
docker compose build --parallel

info "Starting services..."
docker compose up -d

# -----------------------------------------------------------------------------
# 5) Wait for health
# -----------------------------------------------------------------------------
info "Waiting for backend to become healthy..."
for i in {1..30}; do
    if docker compose ps backend | grep -q "(healthy)"; then
        info "Backend is healthy."
        break
    fi
    sleep 2
done

info "Waiting for frontend to become healthy..."
for i in {1..30}; do
    if docker compose ps frontend | grep -q "(healthy)"; then
        info "Frontend is healthy."
        break
    fi
    sleep 2
done

# -----------------------------------------------------------------------------
# 6) Seed database (if a seed script exists)
# -----------------------------------------------------------------------------
if [[ -f ../backend/scripts/seed.py ]]; then
    info "Seeding database..."
    docker compose exec -T backend python scripts/seed.py || warn "Seed script failed, continuing"
fi

# -----------------------------------------------------------------------------
# 7) Summary
# -----------------------------------------------------------------------------
cat <<EOF

${GREEN}✔ LingBo dev environment is up.${NC}

  Frontend    http://localhost:3000
  Backend     http://localhost:8000      (Swagger: /docs)
  Health      http://localhost/health
  Postgres    localhost:5432             (user: lingbo / pass: devpass)
  Redis       localhost:6379

Useful commands:
  docker compose logs -f backend
  docker compose exec backend bash
  docker compose down              # stop
  docker compose down -v           # stop + delete volumes

EOF
