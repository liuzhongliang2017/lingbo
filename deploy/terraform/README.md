# LingBo MVP — Terraform (Aliyun)

This directory provisions the MVP infrastructure on Alibaba Cloud.

## What gets created

| Resource | Purpose | MVP sizing |
| --- | --- | --- |
| VPC + VSwitch + Security Groups | Network isolation | 10.0.0.0/16 |
| ECS (Ubuntu 22.04) | App node — runs Docker / compose / k3s | 2 vCPU, 4 GB |
| EIP | Public IPv4 for SSH + SLB bootstrap | 5 Mbps |
| RDS PostgreSQL 16 | Primary database | 1 vCPU, 1 GB, 20 GB SSD |
| Redis (ApsaraDB) | Cache, Celery broker | 1 GB community |
| OSS bucket | Media + backups | private, lifecycle rules |
| SLB (public) | Public load balancer, 80/443 → ECS:80 | slb.s2.small |
| SSL certificate (free) | HTTPS termination | DV |
| DNS A record | Domain → EIP | TTL 600s |

Estimated cost: **~¥1,070 / month** (well under the ¥3,000 budget). See `outputs.tf`.

## Prerequisites

1. Aliyun account with payment method set up
2. RAM user with `AdministratorAccess` (or a least-privilege policy — see below)
3. Terraform `>= 1.6`
4. Domain registered (or use a free `.cn` for dev)
5. Local tools: `terraform`, `aliyun` CLI (optional)

### RAM policy (least privilege)

```json
{
  "Version": "1",
  "Statement": [
    { "Effect": "Allow", "Action": "vpc:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "ecs:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "rds:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "kvstore:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "oss:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "slb:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "yundun-cert:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "alidns:*", "Resource": "*" },
    { "Effect": "Allow", "Action": "vpc:*Describe*", "Resource": "*" }
  ]
}
```

## Quick start

```bash
cd deploy/terraform

# 1) Initialize
terraform init

# 2) Plan (review changes)
terraform plan -out=tfplan

# 3) Apply
terraform apply tfplan

# 4) Get outputs
terraform output
```

## State storage (recommended)

State should be remote, not local. Two options:

**Option A — OSS backend**

```bash
# Create the bucket once (manual)
aliyun oss mb oss://lingbo-tfstate --region cn-hangzhou
```

Uncomment the `backend "oss"` block in `main.tf` and re-init:

```bash
terraform init -migrate-state
```

**Option B — Terraform Cloud / Spacelift** — same `backend` block, different config.

## Variables

| Name | Default | Description |
| --- | --- | --- |
| `region` | `cn-hangzhou` | Aliyun region |
| `domain` | `lingbo.example.com` | Apex domain |
| `admin_cidr` | `1.2.3.4/32` | CIDR allowed to SSH |
| `ecs_instance_type` | `ecs.t6-c1m2.large` | App node (2C4G burstable) |
| `ecs_password` | — | Sensitive — set via `TF_VAR_ecs_password` |
| `rds_instance_type` | `pg.n2.small.1` | 1C1G PG |
| `db_password` | — | Sensitive |
| `redis_password` | — | Sensitive |
| `oss_bucket_name` | `lingbo-mvp-media` | Must be globally unique |
| `enable_https` | `true` | Provision SLB HTTPS listener |
| `ssl_cert_pem` / `ssl_key_pem` | — | Bring-your-own cert (paste from Aliyun CAS) |

Set sensitive values via env vars or a `*.tfvars` file (git-ignored):

```bash
export TF_VAR_db_password='...'
export TF_VAR_redis_password='...'
export TF_VAR_ecs_password='...'
terraform apply
```

## After `apply`

1. **Get the ECS public IP** from `terraform output ecs_public_ip`
2. **SSH in** with the password you set
3. **Bootstrap the app** — see `../scripts/setup-prod.sh`
4. **Point your domain** (or use the auto-created DNS records)
5. **Install SSL cert** with certbot (or upload the one created by `alicloud_ssl_certificates_service_certificate`)

## Teardown

```bash
terraform destroy
```

⚠️ This deletes everything. The OSS bucket is retained by default — empty it manually if needed.

## MVP → production migration path

When traffic outgrows the single 2C4G ECS:

1. Move Postgres to RDS **HA** edition (1 master + 1 standby) — bump to 2C4G
2. Split the ECS into 2–3 nodes + ALB
3. Move static media out of OSS prefix to CDN (Aliyun CDN)
4. Add a second-region read replica for disaster recovery
5. Migrate from compose to ACK (Aliyun Kubernetes) — manifests already in `../k8s/`
