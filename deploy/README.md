# LingBo MVP — DevOps / Deployment

This directory contains the **complete DevOps scaffolding** for the LingBo MVP:
Docker Compose (dev + prod), Dockerfiles, Nginx reverse proxy, Kubernetes
manifests, Terraform IaC for Aliyun, deployment scripts, monitoring, and
GitHub Actions CI/CD.

```
deploy/
├── docker-compose.yml          # Local development
├── docker-compose.prod.yml     # Production
├── .env.example                # Environment variable template
├── README.md                   # ← you are here
│
├── docker/                     # Dockerfiles
│   ├── frontend.Dockerfile         Next.js (multi-stage, standalone)
│   ├── backend.Dockerfile          FastAPI (dev + prod targets)
│   ├── celery-worker.Dockerfile    Async task workers
│   ├── celery-beat.Dockerfile      Periodic task scheduler
│   └── nginx.Dockerfile            Reverse proxy
│
├── nginx/                      # Nginx config (mounted at runtime)
│   ├── nginx.conf                  Top-level config
│   └── conf.d/default.conf         Server block (HTTP + HTTPS)
│
├── k8s/                        # Kubernetes manifests (future ACK migration)
│   ├── namespace.yaml
│   ├── postgres.yaml               StatefulSet + Service
│   ├── redis.yaml                  StatefulSet + Service
│   ├── backend.yaml                Deployment + HPA + Service
│   ├── frontend.yaml               Deployment + HPA + Service
│   ├── celery.yaml                 Worker + Beat
│   ├── ingress.yaml                nginx-ingress + cert-manager
│   └── secrets.yaml.example        Secret template
│
├── terraform/                  # Aliyun infrastructure
│   ├── main.tf                     ECS + RDS + Redis + OSS + SLB + DNS
│   ├── variables.tf
│   ├── outputs.tf
│   ├── userdata.sh.tftpl           ECS bootstrap
│   └── README.md
│
├── scripts/                    # Operations scripts (all executable)
│   ├── setup-dev.sh                Local environment bootstrap
│   ├── setup-prod.sh               Production environment bootstrap
│   ├── deploy.sh                   Rolling deploy with health check
│   ├── rollback.sh                 Rollback to previous / specified tag
│   ├── backup-db.sh                Daily PostgreSQL backup (cron-driven)
│   ├── restore-db.sh               Restore from backup
│   ├── health-check.sh             6-point health probe
│   └── init-db.sql                 Postgres extensions
│
├── monitoring/                 # Observability
│   ├── prometheus.yml              Scrape config
│   ├── alert-rules.yml             18 alert rules (API/DB/Cache/Host)
│   ├── grafana-dashboard.json      Production overview dashboard
│   └── grafana-provisioning/       Auto-provision datasources/dashboards
│       ├── datasources/prometheus.yml
│       └── dashboards/lingbo.yml
│
└── .github/
    └── workflows/
        ├── ci.yml                  CI (lint + test + build)
        ├── cd.yml                  CD (build & push ACR + deploy via SSH)
        └── pr-check.yml            Lightweight PR checks
```

---

## 1. Local development — quick start

### Prereqs
- Docker Engine ≥ 24 with the **compose v2 plugin**
- `openssl` (for the local self-signed TLS cert)
- Bash 4+
- The `../backend` and `../frontend` source trees present

### One-shot setup

```bash
cd deploy
cp .env.example .env             # dev passwords already set
./scripts/setup-dev.sh           # builds images, generates certs, starts
```

That script:
1. Generates a self-signed TLS cert into `nginx/certs/`
2. `docker compose build --parallel`
3. `docker compose up -d`
4. Waits for backend + frontend to be healthy
5. Prints connection info

| Service   | URL                            | Credentials               |
| --------- | ------------------------------ | ------------------------- |
| Frontend  | http://localhost:3000          | —                         |
| Backend   | http://localhost:8000          | —                         |
| API docs  | http://localhost:8000/docs     | —                         |
| Health    | http://localhost/health        | —                         |
| Postgres  | localhost:5432                 | `lingbo` / `devpass`      |
| Redis     | localhost:6379                 | (no password)             |
| Grafana   | http://localhost:3001 (with `--profile monitoring`) | `admin` / `admin` |

### Start the optional monitoring stack (Prometheus + Grafana)

```bash
docker compose --profile monitoring up -d
```

Grafana: http://localhost:3001 (admin/admin) — the "LingBo MVP — Production
Overview" dashboard is auto-provisioned.

### Tear it down

```bash
docker compose down              # stop, keep data
docker compose down -v           # stop, DELETE volumes
```

---

## 2. Production — full deployment walk-through

### 2.1 Provision the infrastructure

```bash
cd deploy/terraform
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

What you get (all in Aliyun cn-hangzhou):
- 1 × ECS (`ecs.t6-c1m2.large` — 2 vCPU, 4 GB, burstable)
- 1 × RDS PostgreSQL 16 (1 vCPU, 1 GB, 20 GB SSD)
- 1 × ApsaraDB for Redis (1 GB, community edition)
- 1 × OSS bucket (media + backups, lifecycle rules)
- 1 × SLB (public, 5 Mbps, 80/443 → ECS)
- 1 × free DV SSL certificate
- DNS A records for the apex + `www` subdomain

**Cost estimate:** ~¥1,070 / month (well under the ¥3,000 budget). See
`terraform/outputs.tf`.

Capture the outputs:

```bash
terraform output ecs_public_ip
terraform output rds_endpoint
```

### 2.2 Bootstrap the application host

SSH in as the `ubuntu` user:

```bash
ssh ubuntu@$(terraform output -raw ecs_public_ip)
```

Then:

```bash
sudo apt-get install -y git
sudo git clone https://github.com/<org>/lingbo.git /opt/lingbo
cd /opt/lingbo
cp deploy/.env.example deploy/.env
# Edit .env with real secrets (DB password, Redis password, API keys, etc.)
sudo ./deploy/scripts/setup-prod.sh
```

That script:
1. Tunes sysctl / file limits / adds swap
2. Logs in to Aliyun ACR
3. Sets up Let's Encrypt TLS via certbot + auto-renew cron
4. Pulls images
5. Starts the stack
6. Runs the health check
7. Installs a daily 03:00 backup cron

### 2.3 Set up the GitHub Actions secrets

In the GitHub repository **Settings → Secrets and variables → Actions**:

| Secret                 | Description                              |
| ---------------------- | ---------------------------------------- |
| `ACR_USERNAME`         | Aliyun ACR login user                    |
| `ACR_PASSWORD`         | Aliyun ACR login password                |
| `PROD_HOST`            | ECS public IP / DNS                      |
| `PROD_USER`            | SSH user (`ubuntu` by default)           |
| `PROD_SSH_KEY`         | Private SSH key with access to the ECS   |
| `PUBLIC_DOMAIN`        | `lingbo.example.com`                     |
| `ALERT_WEBHOOK_URL`    | (Optional) Slack/WeCom/DingTalk webhook  |
| `GITLEAKS_LICENSE`     | (Optional) For the secret scan step      |

### 2.4 CI / CD flow

```
push / PR open
    │
    ▼
  CI (lint + test + build)
    │
    ▼ (on main)
  CD:
    1. Build backend, frontend, nginx images
    2. Push to Aliyun ACR (tag = git SHA)
    3. SSH into prod ECS
    4. docker compose pull
    5. docker compose up -d
    6. /scripts/health-check.sh
    7. Auto-rollback on failure
    8. Notify via webhook
```

A release tag (`v1.2.3`) triggers the same flow but with the tag itself as
the image tag — useful for hotfixes.

---

## 3. Common operations

### Deploy a new version

```bash
# local
git tag v1.2.3 && git push --tags

# or directly on the prod host
ssh ubuntu@<ip> 'cd /opt/lingbo && ./deploy/scripts/deploy.sh v1.2.3'
```

### Rollback

```bash
# Roll back to the previous known good tag
ssh ubuntu@<ip> 'cd /opt/lingbo && ./deploy/scripts/rollback.sh'

# Or to a specific tag
ssh ubuntu@<ip> 'cd /opt/lingbo && ./deploy/scripts/rollback.sh v1.2.2'
```

The current tag is persisted to `deploy/.current_image_tag` after every
successful deploy, so `rollback.sh` with no argument uses it.

### Backup / restore

```bash
# Backup is installed as a daily cron at 03:00, output → /var/backups/lingbo
ssh ubuntu@<ip> '/opt/lingbo/deploy/scripts/backup-db.sh'

# Restore (DESTRUCTIVE — requires typing YES)
ssh ubuntu@<ip> '/opt/lingbo/deploy/scripts/restore-db.sh /var/backups/lingbo/lingbo-20251201-030000.sql.gz'
```

### Health check

```bash
ssh ubuntu@<ip> '/opt/lingbo/deploy/scripts/health-check.sh'
# or from any host that can reach the public URL
PUBLIC_URL=https://lingbo.example.com /opt/lingbo/deploy/scripts/health-check.sh
```

It checks:
1. nginx `/health` (public)
2. backend `/api/v1/health` (via nginx)
3. frontend `/` (returns 2xx)
4. Celery worker count (via `celery inspect ping`)
5. Postgres connection
6. Redis ping

Sends a webhook to `ALERT_WEBHOOK_URL` on failure.

---

## 4. Monitoring

### What's monitored

- **API** — request rate by status, p50/p95/p99 latency, error rate
- **Postgres** — connection count, replication lag, long-running tx
- **Redis** — memory usage, evictions, hit rate
- **Celery** — worker count, queue length, task success/failure rate
- **Nginx** — 5xx rate
- **Host** — CPU, memory, disk (with 4-hour predict_linear alerting)

### Alert severities

| Severity  | Action                                      | Example                                  |
| --------- | ------------------------------------------- | ---------------------------------------- |
| `critical`| Pages on-call immediately                   | Backend down, DB disk filling in < 4h   |
| `warning` | Files a ticket, surfaces in Grafana          | High error rate, queue backlog          |
| `info`    | Logged for review                            | (reserved)                              |

Add more rules in `monitoring/alert-rules.yml` and `prometheus.yml`'s
`rule_files`.

### Dashboards

The Grafana dashboard (`monitoring/grafana-dashboard.json`) is auto-provisioned.
Edit it in Grafana, then export and overwrite the JSON file.

---

## 5. Disaster recovery

| Scenario                        | RTO               | RPO               | Procedure                                       |
| ------------------------------- | ----------------- | ----------------- | ----------------------------------------------- |
| Single container crash          | < 1 min           | 0                 | `docker compose restart <service>` (auto via `restart: always`) |
| Bad release                     | < 5 min           | 0                 | `rollback.sh`                                   |
| Database corruption             | 1 h               | 24 h              | `restore-db.sh <file>`                          |
| ECS instance loss               | 30 min            | 24 h              | Re-run terraform + restore DB on a fresh ECS    |
| Region failure                  | 4 h               | 24 h              | Provision second region from `terraform/`, restore DB from OSS backup |
| Accidental secret commit        | 1 h               | n/a               | Rotate secret, git filter-repo, force-push      |

**Backups live in two places:**
1. Locally on the host at `/var/backups/lingbo/` (retention: 7 daily / 4 weekly / 6 monthly)
2. In OSS at `oss://$ALIYUN_OSS_BUCKET/backups/db/` (when `aliyun` CLI is configured)

Verify the OSS sync is working after any backup by listing the bucket.

---

## 6. FAQ

**Q: Postgres is rejecting connections after `setup-prod.sh`.**
A: The `POSTGRES_PASSWORD` in `.env` must match the one in `terraform.tfvars`
(the RDS instance was created with the latter). If they mismatch, reset the
RDS password and update `.env`.

**Q: Nginx returns 502 Bad Gateway.**
A: Run `health-check.sh`. If backend is up but nginx can't reach it, check
the upstream DNS — they're linked by Docker network `lingbo-net`.

**Q: The deploy script says "image pull failed".**
A: The ECS isn't logged in to ACR. Run `docker login registry.cn-hangzhou.aliyuncs.com`
with a user that has `cr:*` permission, then retry.

**Q: Celery workers process tasks slowly.**
A: Check the queue length in Grafana. If high, scale workers in
`docker-compose.prod.yml` (`deploy.replicas: 2` → `4`) or in K8s
(`HorizontalPodAutoscaler` in `k8s/celery.yaml`).

**Q: How do I view prod logs?**
A: `docker compose -f /opt/lingbo/deploy/docker-compose.prod.yml logs -f --tail=200 backend`

**Q: How do I scale beyond one ECS?**
A: Switch from `docker compose` to K8s (manifests already in `k8s/`) and
provision an ACK cluster. The app code does not need to change.

**Q: The HMR in dev doesn't work.**
A: Make sure you didn't change the inotify limit: `sudo sysctl fs.inotify.max_user_watches=524288`

---

## 7. Security checklist (MVP)

- [x] All Docker images run as non-root (`uid 10001`)
- [x] TLS termination at nginx (HTTP→HTTPS redirect)
- [x] `Strict-Transport-Security`, CSP, X-Frame-Options headers
- [x] Rate limit (10 req/s) on `/api/v1/*`, stricter on auth endpoints
- [x] `client_max_body_size 100m` (configurable)
- [x] UFW allow-list (SSH from admin CIDR only, HTTP/HTTPS public)
- [x] `unattended-upgrades` enabled
- [x] `.env` is in `.gitignore` (see `deploy/.gitignore` below)
- [x] Secret scan in PR check workflow (gitleaks)
- [ ] OSS bucket is **private** — signed URLs only
- [ ] Database backups are encrypted at rest (RDS does this automatically)

### Recommended `.gitignore` for the deploy dir

```gitignore
.env
.env.local
nginx/certs/
.backup/
*.tfstate
*.tfstate.*
.terraform/
tfplan
tfplan.json
deploy/.current_image_tag
```

---

## 8. File ownership

| Layer            | Path                          | Owner    |
| ---------------- | ----------------------------- | -------- |
| Application      | `backend/`, `frontend/`       | Backend / Frontend agents |
| DevOps / Deploy  | `deploy/`                     | DevOps (this folder)      |
| Documentation    | `docs/`                       | Docs agent                 |

If you change env variable names or service port mappings, update:
- `.env.example`
- `docker-compose.yml` + `docker-compose.prod.yml`
- K8s manifests (`k8s/`)
- This README

---

## 9. Where to look next

- Add **CDN** in front of nginx for static assets (Aliyun CDN, points to `lingbo.example.com`).
- Add **WAF** (Aliyun WAF) before SLB for the first traffic spikes.
- Migrate from compose → ACK once 1 ECS isn't enough (manifests ready in `k8s/`).
- Switch from RDS to **RDS HA** + read-only replica.
- Add **Loki** (logs) and **Tempo** (traces) — both wire into the existing Grafana.
