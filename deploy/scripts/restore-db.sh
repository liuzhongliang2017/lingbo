#!/usr/bin/env bash
# =============================================================================
# LingBo — PostgreSQL restore
# =============================================================================
# Usage:
#   ./scripts/restore-db.sh /var/backups/lingbo/lingbo-20251201-030000.sql.gz
#
# WARNING: this will DROP the current database and replace it.
# The app will be unavailable for the duration.
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Load env
ENV_FILE="${DEPLOY_DIR}/.env"
[[ -f "${ENV_FILE}" ]] || { echo "[restore] env file not found: ${ENV_FILE}"; exit 1; }
set -a; source "${ENV_FILE}"; set +a

BACKUP_FILE="${1:-}"
if [[ -z "${BACKUP_FILE}" ]]; then
    echo "Usage: $0 <path-to-backup.sql.gz>"
    echo
    echo "Available backups:"
    ls -lh /var/backups/lingbo/ 2>/dev/null || echo "  (none — no backup dir)"
    exit 1
fi

[[ -f "${BACKUP_FILE}" ]] || { echo "[restore] File not found: ${BACKUP_FILE}"; exit 1; }

echo "============================================================"
echo "LingBo DB Restore"
echo "============================================================"
echo "Backup file:    ${BACKUP_FILE}"
echo "Target DB:      ${POSTGRES_DB}"
echo "Container:      lingbo-postgres"
echo
echo "WARNING: this is destructive. The current database will be"
echo "         replaced with the contents of the backup file."
echo
read -p "Type 'YES' to continue: " CONFIRM
[[ "${CONFIRM}" == "YES" ]] || { echo "Aborted."; exit 1; }

# -----------------------------------------------------------------------------
# Pre-flight: stop app traffic
# -----------------------------------------------------------------------------
echo "[restore] Stopping backend + workers (keeping postgres + redis up)..."
cd "${DEPLOY_DIR}"
docker compose -f docker-compose.prod.yml stop backend celery-worker celery-beat || \
    docker compose stop backend celery-worker celery-beat || true

# -----------------------------------------------------------------------------
# Drop & recreate
# -----------------------------------------------------------------------------
echo "[restore] Dropping existing database ${POSTGRES_DB}..."
docker exec lingbo-postgres psql -U "${POSTGRES_USER}" -d postgres -c \
    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '${POSTGRES_DB}' AND pid <> pg_backend_pid();" >/dev/null
docker exec lingbo-postgres psql -U "${POSTGRES_USER}" -d postgres -c \
    "DROP DATABASE IF EXISTS ${POSTGRES_DB};" >/dev/null
docker exec lingbo-postgres psql -U "${POSTGRES_USER}" -d postgres -c \
    "CREATE DATABASE ${POSTGRES_DB} OWNER ${POSTGRES_USER};" >/dev/null

# -----------------------------------------------------------------------------
# Restore
# -----------------------------------------------------------------------------
echo "[restore] Importing ${BACKUP_FILE}..."
if [[ "${BACKUP_FILE}" == *.gz ]]; then
    gunzip -c "${BACKUP_FILE}" | docker exec -i lingbo-postgres psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -v ON_ERROR_STOP=1 >/dev/null
else
    cat "${BACKUP_FILE}" | docker exec -i lingbo-postgres psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -v ON_ERROR_STOP=1 >/dev/null
fi

# -----------------------------------------------------------------------------
# Verify
# -----------------------------------------------------------------------------
TABLES=$(docker exec lingbo-postgres psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -tAc "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';")
echo "[restore] Public tables: ${TABLES}"

# -----------------------------------------------------------------------------
# Bring app back up
# -----------------------------------------------------------------------------
echo "[restore] Restarting app services..."
cd "${DEPLOY_DIR}"
docker compose -f docker-compose.prod.yml up -d || docker compose up -d

echo "[restore] Done — running health check..."
sleep 10
"${DEPLOY_DIR}/scripts/health-check.sh" || echo "[restore] WARN: health check reported issues"
