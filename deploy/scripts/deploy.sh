#!/usr/bin/env bash
# =============================================================================
# LingBo — production deploy script
# =============================================================================
# Usage:
#   ./scripts/deploy.sh                  # pull main, redeploy
#   ./scripts/deploy.sh v1.2.3           # deploy specific tag
#   IMAGE_TAG=v1.2.3 ./scripts/deploy.sh # alt invocation
#
# Strategy: pull latest, then rolling restart. If health-check fails,
# trigger rollback (./scripts/rollback.sh).
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()  { printf "${GREEN}[deploy]${NC} %s\n" "$*"; }
warn()  { printf "${YELLOW}[deploy]${NC} %s\n" "$*"; }
err()   { printf "${RED}[deploy]${NC} %s\n" "$*" >&2; }

# -----------------------------------------------------------------------------
# Parse args / env
# -----------------------------------------------------------------------------
APP_ROOT="$(cd "${DEPLOY_DIR}/.." && pwd)"  # /opt/lingbo
TARGET_TAG="${1:-${IMAGE_TAG:-}}"

if [[ -z "${TARGET_TAG}" ]]; then
    info "No tag specified — using 'main' (latest)"
    TARGET_TAG="latest"
fi

# -----------------------------------------------------------------------------
# Record the previously running image so we can roll back to it
# -----------------------------------------------------------------------------
PREVIOUS_TAG=""
if [[ -f "${DEPLOY_DIR}/.current_image_tag" ]]; then
    PREVIOUS_TAG=$(cat "${DEPLOY_DIR}/.current_image_tag")
    info "Previous deployed tag: ${PREVIOUS_TAG}"
fi

# -----------------------------------------------------------------------------
# 1) Pull latest code
# -----------------------------------------------------------------------------
info "Pulling latest code from main..."
cd "${APP_ROOT}"
if [[ -d .git ]]; then
    git fetch --tags origin
    git pull --ff-only origin main
else
    warn "No git repo at ${APP_ROOT} — skipping source pull"
fi

# -----------------------------------------------------------------------------
# 2) Update IMAGE_TAG in .env
# -----------------------------------------------------------------------------
if grep -q '^IMAGE_TAG=' "${DEPLOY_DIR}/.env"; then
    sed -i.bak "s/^IMAGE_TAG=.*/IMAGE_TAG=${TARGET_TAG}/" "${DEPLOY_DIR}/.env"
else
    echo "IMAGE_TAG=${TARGET_TAG}" >> "${DEPLOY_DIR}/.env"
fi
info "IMAGE_TAG set to ${TARGET_TAG}"

# -----------------------------------------------------------------------------
# 3) Pull new images
# -----------------------------------------------------------------------------
info "Pulling new images from ACR..."
cd "${DEPLOY_DIR}"
docker compose -f docker-compose.prod.yml pull

# -----------------------------------------------------------------------------
# 4) Start / restart services (rolling)
# -----------------------------------------------------------------------------
info "Applying new configuration..."
docker compose -f docker-compose.prod.yml up -d --remove-orphans

# -----------------------------------------------------------------------------
# 5) Wait + health check
# -----------------------------------------------------------------------------
info "Waiting for services to stabilize..."
sleep 15

if ! "${DEPLOY_DIR}/scripts/health-check.sh"; then
    err "Health check failed after deploy!"
    if [[ -n "${PREVIOUS_TAG}" ]]; then
        err "Auto-rolling back to ${PREVIOUS_TAG}..."
        IMAGE_TAG="${PREVIOUS_TAG}" "${DEPLOY_DIR}/scripts/rollback.sh"
        exit 1
    else
        err "No previous tag recorded — manual intervention required"
        exit 1
    fi
fi

# -----------------------------------------------------------------------------
# 6) Persist current tag for future rollback
# -----------------------------------------------------------------------------
echo "${TARGET_TAG}" > "${DEPLOY_DIR}/.current_image_tag"

# -----------------------------------------------------------------------------
# 7) Cleanup dangling images (keep last 5)
# -----------------------------------------------------------------------------
info "Pruning dangling Docker images..."
docker image prune -f

info "✔ Deploy complete: ${TARGET_TAG}"
