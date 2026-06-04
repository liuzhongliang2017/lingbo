#!/usr/bin/env bash
# =============================================================================
# LingBo — health check
# =============================================================================
# Usage:
#   ./scripts/health-check.sh
#   ./scripts/health-check.sh --quiet
#
# Checks:
#   1. nginx responds on /health
#   2. backend /health endpoint returns ok
#   3. frontend root returns 2xx
#   4. celery worker count > 0
#   5. postgres connection works
#   6. redis ping
#
# Exit codes:
#   0  all healthy
#   1  one or more checks failed
#   2  usage error
# =============================================================================
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEPLOY_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

QUIET=0
if [[ "${1:-}" == "--quiet" ]]; then
    QUIET=1
fi

# Load .env for host / port
ENV_FILE="${DEPLOY_DIR}/.env"
[[ -f "${ENV_FILE}" ]] || { echo "[health] .env not found: ${ENV_FILE}"; exit 2; }
set -a; source "${ENV_FILE}"; set +a

PUBLIC_URL="${PUBLIC_URL:-http://localhost}"
NGINX_HEALTH_URL="${PUBLIC_URL}/health"
BACKEND_HEALTH_URL="${PUBLIC_URL}/api/v1/health"
FRONTEND_URL="${PUBLIC_URL}/"

FAIL=0
WARN=0

log_ok()   { [[ $QUIET -eq 0 ]] && printf "\033[0;32m✔\033[0m %s\n" "$*" || true; }
log_warn() { WARN=$((WARN+1)); [[ $QUIET -eq 0 ]] && printf "\033[1;33m⚠\033[0m %s\n" "$*"; }
log_fail() { FAIL=$((FAIL+1)); printf "\033[0;31m✘\033[0m %s\n" "$*" >&2; }

section() { [[ $QUIET -eq 0 ]] && printf "\n\033[1m== %s ==\033[0m\n" "$*"; }

# -----------------------------------------------------------------------------
# 1) Nginx
# -----------------------------------------------------------------------------
section "Nginx"
HTTP_CODE=$(curl -fsS -o /dev/null -w '%{http_code}' --max-time 5 "${NGINX_HEALTH_URL}" 2>/dev/null || echo "000")
if [[ "${HTTP_CODE}" =~ ^2 ]]; then
    log_ok "Nginx /health → ${HTTP_CODE}"
else
    log_fail "Nginx /health → ${HTTP_CODE} (expected 2xx)"
fi

# -----------------------------------------------------------------------------
# 2) Backend
# -----------------------------------------------------------------------------
section "Backend"
HTTP_CODE=$(curl -fsS -o /dev/null -w '%{http_code}' --max-time 5 "${BACKEND_HEALTH_URL}" 2>/dev/null || echo "000")
if [[ "${HTTP_CODE}" =~ ^2 ]]; then
    log_ok "Backend /api/v1/health → ${HTTP_CODE}"
else
    log_fail "Backend /api/v1/health → ${HTTP_CODE} (expected 2xx)"

    # Try a direct check (skip nginx) for diagnosis
    DIRECT=$(docker exec lingbo-backend curl -fsS -o /dev/null -w '%{http_code}' --max-time 5 "http://localhost:8000/health" 2>/dev/null || echo "000")
    if [[ "${DIRECT}" =~ ^2 ]]; then
        log_warn "  Direct backend is OK (${DIRECT}) — issue is between nginx and backend"
    else
        log_warn "  Direct backend is also failing (${DIRECT}) — backend itself is down"
    fi
fi

# -----------------------------------------------------------------------------
# 3) Frontend
# -----------------------------------------------------------------------------
section "Frontend"
HTTP_CODE=$(curl -fsS -o /dev/null -w '%{http_code}' --max-time 10 "${FRONTEND_URL}" 2>/dev/null || echo "000")
if [[ "${HTTP_CODE}" =~ ^2 ]]; then
    log_ok "Frontend / → ${HTTP_CODE}"
else
    log_fail "Frontend / → ${HTTP_CODE} (expected 2xx)"
fi

# -----------------------------------------------------------------------------
# 4) Celery worker
# -----------------------------------------------------------------------------
section "Celery"
PING=$(docker exec lingbo-celery-worker celery -A app.worker.celery_app inspect ping -t 5 2>&1 || true)
if echo "${PING}" | grep -q '"pong"'; then
    WORKER_COUNT=$(echo "${PING}" | grep -c '"pong"')
    log_ok "Celery workers online: ${WORKER_COUNT}"
else
    log_fail "No celery workers responded to ping"
fi

# -----------------------------------------------------------------------------
# 5) Postgres
# -----------------------------------------------------------------------------
section "Postgres"
PG_OK=$(docker exec lingbo-postgres pg_isready -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" 2>&1 | grep -c "accepting connections" || true)
if [[ ${PG_OK} -gt 0 ]]; then
    # Also verify we can run a query
    QUERY_OK=$(docker exec lingbo-postgres psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -tAc "SELECT 1" 2>/dev/null || echo "")
    if [[ "${QUERY_OK}" == "1" ]]; then
        log_ok "Postgres is accepting connections and queries work"
    else
        log_fail "Postgres is up but queries are failing"
    fi
else
    log_fail "Postgres is not accepting connections"
fi

# -----------------------------------------------------------------------------
# 6) Redis
# -----------------------------------------------------------------------------
section "Redis"
REDIS_AUTH=""
[[ -n "${REDIS_PASSWORD:-}" ]] && REDIS_AUTH="-a ${REDIS_PASSWORD} --no-auth-warning"
PONG=$(docker exec lingbo-redis redis-cli ${REDIS_AUTH} ping 2>&1 | tr -d '\r' || echo "")
if [[ "${PONG}" == "PONG" ]]; then
    log_ok "Redis ping → PONG"
else
    log_fail "Redis ping failed: ${PONG}"
fi

# -----------------------------------------------------------------------------
# Summary + alert
# -----------------------------------------------------------------------------
section "Summary"
if [[ ${FAIL} -eq 0 ]]; then
    log_ok "All critical checks passed (${WARN} warning(s))"
    EXIT_CODE=0
else
    log_fail "${FAIL} critical check(s) failed"
    EXIT_CODE=1
fi

# Send alert webhook on failure
if [[ ${EXIT_CODE} -ne 0 && -n "${ALERT_WEBHOOK_URL:-}" ]]; then
    MSG="LingBo health check FAILED — ${FAIL} check(s) failing on $(hostname)"
    curl -fsS -m 5 -X POST -H "Content-Type: application/json" \
        -d "{\"title\":\"LingBo health check FAILED\",\"message\":\"${MSG}\"}" \
        "${ALERT_WEBHOOK_URL}" >/dev/null 2>&1 || true
fi

exit ${EXIT_CODE}
