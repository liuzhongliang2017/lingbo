#!/usr/bin/env bash
# =============================================================================
# LingBo — production environment setup
# =============================================================================
# Usage (run on the prod ECS as root or sudo):
#   sudo ./scripts/setup-prod.sh
#
# This is a one-time bootstrap. It assumes:
#   - The ECS was provisioned by Terraform (docker + ufw already installed)
#   - You have cloned the repo into /opt/lingbo
#   - You have filled in real secrets in /opt/lingbo/deploy/.env
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
DEPLOY_DIR="${APP_ROOT}/deploy"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()  { printf "${GREEN}[setup-prod]${NC} %s\n" "$*"; }
warn()  { printf "${YELLOW}[setup-prod]${NC} %s\n" "$*"; }
err()   { printf "${RED}[setup-prod]${NC} %s\n" "$*" >&2; }

# Must be root
if [[ $EUID -ne 0 ]]; then
    err "Please run as root: sudo $0"
    exit 1
fi

# -----------------------------------------------------------------------------
# 1) Sanity checks
# -----------------------------------------------------------------------------
info "Sanity checks..."
[[ -d "${DEPLOY_DIR}" ]]              || { err "Deploy dir not found: ${DEPLOY_DIR}"; exit 1; }
[[ -f "${DEPLOY_DIR}/.env" ]]          || { err ".env missing. Copy from .env.example and fill in real secrets."; exit 1; }
[[ -f "${DEPLOY_DIR}/docker-compose.prod.yml" ]] || { err "docker-compose.prod.yml missing"; exit 1; }
command -v docker >/dev/null          || { err "docker not installed. Run terraform apply first."; exit 1; }
command -v docker compose >/dev/null  || { err "docker compose v2 plugin missing."; exit 1; }

# -----------------------------------------------------------------------------
# 2) OS tuning
# -----------------------------------------------------------------------------
info "Tuning OS for production..."

# Kernel parameters for high-concurrency web traffic
cat >/etc/sysctl.d/99-lingbo.conf <<'EOF'
# Web / proxy tuning
net.core.somaxconn = 65535
net.core.netdev_max_backlog = 65535
net.ipv4.tcp_max_syn_backlog = 65535
net.ipv4.tcp_tw_reuse = 1
net.ipv4.tcp_fin_timeout = 10
net.ipv4.ip_local_port_range = 1024 65535
fs.file-max = 2097152
fs.nr_open = 1048576
EOF
sysctl --system || warn "sysctl reload failed, continuing"

# Limits for docker / app user
cat >/etc/security/limits.d/99-lingbo.conf <<'EOF'
* soft nofile 65535
* hard nofile 65535
root soft nofile 65535
root hard nofile 65535
EOF

# Swap (only if missing and we have memory headroom)
if [[ ! -f /swapfile ]] && (( $(free -g | awk '/^Mem:/ {print $2}') < 8 )); then
    warn "Adding 2GB swap (low memory host)."
    fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# -----------------------------------------------------------------------------
# 3) Login to Aliyun ACR + pull images
# -----------------------------------------------------------------------------
info "Logging in to Aliyun Container Registry..."
source "${DEPLOY_DIR}/.env"
: "${ACR_REGISTRY:?ACR_REGISTRY must be set in .env}"
docker login "${ACR_REGISTRY}" -u "${ALIBABA_CLOUD_USERNAME:-}" -p "${ALIBABA_CLOUD_PASSWORD:-}" 2>/dev/null || \
    warn "ACR login skipped (set ALIBABA_CLOUD_USERNAME/PASSWORD or use aliyun-cli)."

# -----------------------------------------------------------------------------
# 4) SSL cert (certbot + Let's Encrypt)
# -----------------------------------------------------------------------------
info "Setting up TLS certificates..."
DOMAIN_FROM_ENV="${DOMAIN:-lingbo.example.com}"
mkdir -p "${DEPLOY_DIR}/nginx/certs" /var/www/certbot

if [[ ! -f "${DEPLOY_DIR}/nginx/certs/fullchain.pem" ]]; then
    if command -v certbot >/dev/null 2>&1; then
        certbot certonly --webroot -w /var/www/certbot \
            -d "${DOMAIN_FROM_ENV}" -d "www.${DOMAIN_FROM_ENV}" \
            --non-interactive --agree-tos --register-unsafely-without-email \
            --cert-name lingbo
        # Copy into nginx mount
        cp "/etc/letsencrypt/live/lingbo/fullchain.pem" "${DEPLOY_DIR}/nginx/certs/"
        cp "/etc/letsencrypt/live/lingbo/privkey.pem"   "${DEPLOY_DIR}/nginx/certs/"
        # Auto-renew timer
        (crontab -l 2>/dev/null; echo "0 3 * * * certbot renew --quiet && docker exec lingbo-nginx nginx -s reload") | crontab -
    else
        warn "certbot not installed — install it: apt-get install -y certbot"
        warn "Or upload a cert manually into ${DEPLOY_DIR}/nginx/certs/"
    fi
else
    info "Certs already present in nginx/certs/"
fi

# -----------------------------------------------------------------------------
# 5) Pull + start
# -----------------------------------------------------------------------------
info "Pulling images from ACR..."
cd "${DEPLOY_DIR}"
docker compose -f docker-compose.prod.yml pull

info "Starting services..."
docker compose -f docker-compose.prod.yml up -d

# -----------------------------------------------------------------------------
# 6) Health check
# -----------------------------------------------------------------------------
info "Running health check..."
sleep 10
"${DEPLOY_DIR}/scripts/health-check.sh" || warn "Health check reported issues — inspect with: docker compose -f docker-compose.prod.yml ps"

# -----------------------------------------------------------------------------
# 7) Install cron jobs
# -----------------------------------------------------------------------------
info "Installing daily backup cron..."
CRON_LINE="0 3 * * * ${DEPLOY_DIR}/scripts/backup-db.sh >> /var/log/lingbo/backup.log 2>&1"
( crontab -l 2>/dev/null | grep -v 'backup-db.sh' ; echo "${CRON_LINE}" ) | crontab -

info "Installing logrotate..."
cat >/etc/logrotate.d/lingbo <<'EOF'
/var/log/lingbo/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0640 root root
    sharedscripts
    postrotate
        docker exec lingbo-nginx nginx -s reload >/dev/null 2>&1 || true
    endscript
}
EOF

# -----------------------------------------------------------------------------
# 8) Summary
# -----------------------------------------------------------------------------
cat <<EOF

${GREEN}✔ LingBo production environment is up.${NC}

  Public URL     https://${DOMAIN_FROM_ENV}
  Status         docker compose -f ${DEPLOY_DIR}/docker-compose.prod.yml ps
  Logs           docker compose -f ${DEPLOY_DIR}/docker-compose.prod.yml logs -f
  Backup         crontab -l  (daily at 03:00)
  SSL            /etc/letsencrypt/live/lingbo/

EOF
