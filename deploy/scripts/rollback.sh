#!/usr/bin/env bash
# =============================================================================
# LingBo — rollback script
# =============================================================================
# Usage:
#   ./scripts/rollback.sh                   # roll back to .current_image_tag
#   ./scripts/rollback.sh v1.2.2            # roll back to a specific tag
#   IMAGE_TAG=v1.2.2 ./scripts/rollback.sh  # alt invocation
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { printf "${GREEN}[rollback]${NC} %s\n" "$*"; }
warn()  { printf "${YELLOW}[rollback]${NC} %s\n" "$*"; }
err()   { printf "${RED}[rollback]${NC} %s\n" "$*" >&2; }

# -----------------------------------------------------------------------------
# Determine target tag
# -----------------------------------------------------------------------------
TARGET_TAG="${1:-${IMAGE_TAG:-}}"
if [[ -z "${TARGET_TAG}" ]]; then
    if [[ -f "${DEPLOY_DIR}/.current_image_tag" ]]; then
        # Need to find a known good tag — try last 5 git tags
        APP_ROOT="$(cd "${DEPLOY_DIR}/.." && pwd)"
        if [[ -d "${APP_ROOT}/.git" ]]; then
            TARGET_TAG=$(git tag --sort=-creatordate | head -n 5 | tail -n 1 || echo "")
        fi
    fi
fi

if [[ -z "${TARGET_TAG}" ]]; then
    err "No rollback tag specified and no history available."
    err "Usage: $0 <image-tag>"
    exit 1
fi

info "Rolling back to tag: ${TARGET_TAG}"

# -----------------------------------------------------------------------------
# Update .env + redeploy
# -----------------------------------------------------------------------------
cd "${DEPLOY_DIR}"

if grep -q '^IMAGE_TAG=' .env; then
    sed -i.bak "s/^IMAGE_TAG=.*/IMAGE_TAG=${TARGET_TAG}/" .env
else
    echo "IMAGE_TAG=${TARGET_TAG}" >> .env
fi

info "Pulling previous image..."
docker compose -f docker-compose.prod.yml pull

info "Bringing services up..."
docker compose -f docker-compose.prod.yml up -d

# -----------------------------------------------------------------------------
# Health check
# -----------------------------------------------------------------------------
sleep 15
if "${DEPLOY_DIR}/scripts/health-check.sh"; then
    info "✔ Rollback complete and healthy"
    echo "${TARGET_TAG}" > "${DEPLOY_DIR}/.current_image_tag"
else
    err "Rollback finished but health check is failing — manual intervention required"
    exit 1
fi
