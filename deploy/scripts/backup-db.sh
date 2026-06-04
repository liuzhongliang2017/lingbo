#!/usr/bin/env bash
# =============================================================================
# LingBo — PostgreSQL backup
# =============================================================================
# Usage:
#   ./scripts/backup-db.sh                # local docker postgres
#   ./scripts/backup-db.sh /path/to/.env  # specify env file
#
# Output: timestamped .sql.gz files in /var/backups/lingbo/
# Retention: 7 daily, 4 weekly, 6 monthly (configurable)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Load env
ENV_FILE="${1:-${DEPLOY_DIR}/.env}"
[[ -f "${ENV_FILE}" ]] || { echo "[backup] env file not found: ${ENV_FILE}"; exit 1; }
set -a; source "${ENV_FILE}"; set +a

BACKUP_DIR="${BACKUP_DIR:-/var/backups/lingbo}"
mkdir -p "${BACKUP_DIR}"

# Format: lingbo-YYYYMMDD-HHMMSS.sql.gz
TS=$(date -u +%Y%m%d-%H%M%S)
FILENAME="lingbo-${TS}.sql.gz"
FILEPATH="${BACKUP_DIR}/${FILENAME}"

echo "[backup] Starting backup → ${FILEPATH}"

# Run pg_dump inside the postgres container
docker exec lingbo-postgres pg_dump \
    -U "${POSTGRES_USER}" \
    -d "${POSTGRES_DB}" \
    --no-owner --no-acl --clean --if-exists --quote-all-identifiers \
    | gzip -9 > "${FILEPATH}"

# Verify
FILESIZE=$(stat -c%s "${FILEPATH}" 2>/dev/null || stat -f%z "${FILEPATH}")
if [[ ${FILESIZE} -lt 1024 ]]; then
    echo "[backup] ERROR: backup is suspiciously small (${FILESIZE} bytes). Aborting."
    exit 1
fi

echo "[backup] OK — ${FILEPATH} (${FILESIZE} bytes)"

# -----------------------------------------------------------------------------
# Retention: 7 daily, 4 weekly, 6 monthly
# -----------------------------------------------------------------------------
echo "[backup] Pruning old backups..."
DAILY_KEEP=7
WEEKLY_KEEP=4
MONTHLY_KEEP=6

# Keep last 7 dailies
find "${BACKUP_DIR}" -maxdepth 1 -name 'lingbo-*.sql.gz' -mtime +7 -delete 2>/dev/null || true

# Keep last 4 weekly (one per week)
WEEKLIES=$(find "${BACKUP_DIR}" -maxdepth 1 -name 'lingbo-*.sql.gz' -mtime +7 | sort -r | head -n "${WEEKLY_KEEP}")
ALL_OLD=$(find "${BACKUP_DIR}" -maxdepth 1 -name 'lingbo-*.sql.gz' -mtime +7)
for f in ${ALL_OLD}; do
    if ! echo "${WEEKLIES}" | grep -qx "${f}"; then
        rm -f "${f}"
    fi
done

# Monthly: keep last 6 months' first-of-month snapshot
MONTHLIES=$(find "${BACKUP_DIR}" -maxdepth 1 -name 'lingbo-*.sql.gz' -mtime +30 | sort -r | awk -F'-' 'NR==1 || $2$3 != prev {print; prev = $2$3}' | head -n "${MONTHLY_KEEP}")
ALL_VERY_OLD=$(find "${BACKUP_DIR}" -maxdepth 1 -name 'lingbo-*.sql.gz' -mtime +30)
for f in ${ALL_VERY_OLD}; do
    if ! echo "${MONTHLIES}" | grep -qx "${f}"; then
        rm -f "${f}"
    fi
done

REMAINING=$(find "${BACKUP_DIR}" -maxdepth 1 -name 'lingbo-*.sql.gz' | wc -l)
echo "[backup] Done — ${REMAINING} backups retained in ${BACKUP_DIR}"

# -----------------------------------------------------------------------------
# Optional: sync to OSS
# -----------------------------------------------------------------------------
if [[ -n "${ALIYUN_OSS_BUCKET:-}" ]] && command -v aliyun >/dev/null 2>&1; then
    echo "[backup] Syncing to OSS bucket ${ALIYUN_OSS_BUCKET}..."
    aliyun oss cp "${FILEPATH}" "oss://${ALIYUN_OSS_BUCKET}/backups/db/${FILENAME}" --force || \
        echo "[backup] WARN: OSS upload failed, local backup is still safe"
fi

# -----------------------------------------------------------------------------
# Optional: alert on failure
# -----------------------------------------------------------------------------
if [[ -n "${ALERT_WEBHOOK_URL:-}" ]]; then
    curl -fsS -m 5 -X POST -H "Content-Type: application/json" \
        -d "{\"title\":\"LingBo DB backup OK\",\"message\":\"${FILEPATH} (${FILESIZE} bytes)\"}" \
        "${ALERT_WEBHOOK_URL}" >/dev/null || true
fi
