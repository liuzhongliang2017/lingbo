# =============================================================================
# LingBo MVP — Aliyun Infrastructure as Code
# =============================================================================
# MVP footprint:
#   - 1 ECS  (2 vCPU / 4 GB) — runs docker compose / k3s
#   - 1 RDS PostgreSQL (1 vCPU / 1 GB, 20 GB SSD)
#   - 1 Redis (1 GB, standard)
#   - 1 OSS bucket (media + backups)
#   - 1 SLB  (public, 443 -> ECS:80)
#   - 1 domain (Aliyun DNS) + free SSL cert
# Estimated total: < ¥3,000 / month
# =============================================================================

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    alicloud = {
      source  = "aliyun/alicloud"
      version = "~> 1.220"
    }
  }

  # Store state in OSS (recommended for team) — see README.md
  # backend "oss" {
  #   bucket = "lingbo-tfstate"
  #   key    = "prod/terraform.tfstate"
  #   region = "cn-hangzhou"
  # }
}

provider "alicloud" {
  region = var.region
  # Credentials come from environment variables (recommended):
  #   ALICLOUD_ACCESS_KEY
  #   ALICLOUD_SECRET_KEY
  #   ALICLOUD_REGION
}

# -----------------------------------------------------------------------------
# Network — VPC, VSwitch, Security Groups
# -----------------------------------------------------------------------------
resource "alicloud_vpc" "main" {
  name       = "lingbo-vpc"
  cidr_block = "10.0.0.0/16"
}

resource "alicloud_vswitch" "main" {
  vpc_id            = alicloud_vpc.main.id
  cidr_block        = "10.0.1.0/24"
  availability_zone = "${var.region}a"
}

resource "alicloud_security_group" "ecs" {
  name        = "lingbo-ecs-sg"
  description = "Security group for LingBo ECS"
  vpc_id      = alicloud_vpc.main.id
}

resource "alicloud_security_group_rule" "ecs_http_in" {
  type              = "ingress"
  ip_protocol       = "tcp"
  port_range        = "80/80"
  security_group_id = alicloud_security_group.ecs.id
  cidr_ip           = "0.0.0.0/0"
  description       = "Allow HTTP from SLB"
}

resource "alicloud_security_group_rule" "ecs_https_in" {
  type              = "ingress"
  ip_protocol       = "tcp"
  port_range        = "443/443"
  security_group_id = alicloud_security_group.ecs.id
  cidr_ip           = "0.0.0.0/0"
  description       = "Allow HTTPS from SLB"
}

resource "alicloud_security_group_rule" "ecs_ssh_in" {
  type              = "ingress"
  ip_protocol       = "tcp"
  port_range        = "22/22"
  security_group_id = alicloud_security_group.ecs.id
  cidr_ip           = var.admin_cidr
  description       = "Allow SSH from admin network"
}

resource "alicloud_security_group_rule" "ecs_all_out" {
  type              = "egress"
  ip_protocol       = "all"
  port_range        = "-1/-1"
  security_group_id = alicloud_security_group.ecs.id
  cidr_ip           = "0.0.0.0/0"
}

# -----------------------------------------------------------------------------
# ECS — single node for MVP
# -----------------------------------------------------------------------------
data "alicloud_images" "ubuntu_22" {
  name_regex  = "^ubuntu_22_04_x64"
  most_recent = true
  owners      = "system"
}

resource "alicloud_instance" "app" {
  instance_name              = "lingbo-app"
  image_id                   = data.alicloud_images.ubuntu_22.images[0].id
  instance_type              = var.ecs_instance_type
  security_groups            = [alicloud_security_group.ecs.id]
  vswitch_id                 = alicloud_vswitch.main.id
  internet_max_bandwidth_out = 5 # Mbps
  password                   = var.ecs_password
  instance_charge_type       = "PostPaid"
  system_disk_category       = "cloud_essd"
  system_disk_size           = 40

  # User data — bootstrap Docker + compose
  user_data = base64encode(templatefile("${path.module}/userdata.sh.tftpl", {
    domain = var.domain
  }))

  tags = {
    Name        = "lingbo-app"
    Environment = "production"
    Project     = "lingbo-mvp"
  }
}

# EIP for the ECS so we can SSH before SLB is ready
resource "alicloud_eip" "app" {
  bandwidth            = "5"
  internet_charge_type = "PayByTraffic"
  payment_type         = "PayAsYouGo"
}

resource "alicloud_eip_association" "app" {
  allocation_id = alicloud_eip.app.id
  instance_id   = alicloud_instance.app.id
}

# -----------------------------------------------------------------------------
# RDS — PostgreSQL 16
# -----------------------------------------------------------------------------
resource "alicloud_db_instance" "postgres" {
  engine                   = "PostgreSQL"
  engine_version           = "16.0"
  instance_type            = var.rds_instance_type
  instance_storage         = 20
  storage_type             = "cloud_essd"
  storage_iops             = 0
  vswitch_id               = alicloud_vswitch.main.id
  security_group_ids       = [alicloud_security_group.ecs.id]
  instance_name            = "lingbo-pg"
  db_instance_storage_type = "cloud_essd"

  # Backup
  backup_retention_period = 7
  preferred_backup_time   = "02:00Z-03:00Z"
  preferred_backup_period = "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday"

  # Maintenance
  maintain_time = "03:00Z-04:00Z"

  # Networking
  connection_string_prefix = "lingbo-pg"
  port                     = 5432

  tags = {
    Name        = "lingbo-pg"
    Environment = "production"
  }
}

resource "alicloud_db_account" "app" {
  db_instance_id   = alicloud_db_instance.postgres.id
  account_name     = var.db_user
  account_password = var.db_password
  account_type     = "Super"
}

resource "alicloud_db_database" "app" {
  instance_id   = alicloud_db_instance.postgres.id
  name          = var.db_name
  character_set = "UTF8"
}

# -----------------------------------------------------------------------------
# Redis (Aliyun Redis = ApsaraDB for Redis / KVStore)
# -----------------------------------------------------------------------------
resource "alicloud_kvstore_instance" "redis" {
  instance_class = var.redis_instance_class
  instance_name  = "lingbo-redis"
  password       = var.redis_password
  vpc_id         = alicloud_vpc.main.id
  vswitch_id     = alicloud_vswitch.main.id
  security_ips   = ["10.0.0.0/16"]

  # 1 GB community edition
  engine_version = "7.0"
  capacity       = 1
  zone_id        = "${var.region}a"

  tags = {
    Name        = "lingbo-redis"
    Environment = "production"
  }
}

# -----------------------------------------------------------------------------
# OSS bucket — media + backups
# -----------------------------------------------------------------------------
resource "alicloud_oss_bucket" "media" {
  bucket = var.oss_bucket_name
  acl    = "private"

  # Lifecycle: archive cold data after 90d, delete after 365d
  lifecycle_rule {
    id      = "archive-old"
    enabled = true
    prefix  = "uploads/"

    transitions {
      days          = 90
      storage_class = "IA"
    }
    transitions {
      days          = 180
      storage_class = "Archive"
    }
    expiration {
      days = 365
    }
  }

  lifecycle_rule {
    id      = "cleanup-tmp"
    enabled = true
    prefix  = "tmp/"

    expiration {
      days = 7
    }
  }

  tags = {
    Name        = var.oss_bucket_name
    Environment = "production"
  }
}

# -----------------------------------------------------------------------------
# SSL certificate (free DV cert from Aliyun CAS)
# -----------------------------------------------------------------------------
resource "alicloud_ssl_certificates_service_certificate" "default" {
  count = var.enable_https ? 1 : 0
  cert  = var.ssl_cert_pem
  key   = var.ssl_key_pem
  name  = "lingbo-cert"
}

# -----------------------------------------------------------------------------
# SLB — Application Load Balancer
# Fronts 80/443 on the public side, forwards to ECS:80
# -----------------------------------------------------------------------------
resource "alicloud_slb" "main" {
  name                 = "lingbo-slb"
  internet             = true
  internet_charge_type = "PayByTraffic"
  bandwidth            = 5
  spec                 = "slb.s2.small" # 5k connections, 100 Mbps
  vswitch_id           = alicloud_vswitch.main.id
  address_type         = "internet"

  tags = {
    Name        = "lingbo-slb"
    Environment = "production"
  }
}

# HTTPS listener
resource "alicloud_slb_listener" "https" {
  count                 = var.enable_https ? 1 : 0
  load_balancer_id      = alicloud_slb.main.id
  frontend_port         = 443
  backend_port          = 80
  protocol              = "https"
  bandwidth             = 5
  health_check          = "on"
  health_check_uri      = "/health"
  health_check_method   = "HEAD"
  healthy_threshold     = 3
  unhealthy_threshold   = 3
  health_check_timeout  = 5
  health_check_interval = 10
  ssl_certificates_id   = try(alicloud_ssl_certificates_service_certificate.default[0].id, "")
  tls_cipher_policy     = "tls_cipher_policy_1_2_1_3"
}

# HTTP listener (redirects to HTTPS in nginx)
resource "alicloud_slb_listener" "http" {
  load_balancer_id      = alicloud_slb.main.id
  frontend_port         = 80
  backend_port          = 80
  protocol              = "tcp"
  bandwidth             = 5
  health_check          = "on"
  health_check_uri      = "/health"
  health_check_method   = "HEAD"
  healthy_threshold     = 3
  unhealthy_threshold   = 3
  health_check_timeout  = 5
  health_check_interval = 10
}

# ECS server group attached to the SLB
resource "alicloud_slb_server_group" "main" {
  name             = "lingbo-server-group"
  load_balancer_id = alicloud_slb.main.id
  servers {
    server_id   = alicloud_instance.app.id
    server_type = "ecs"
    port        = 80
    weight      = 100
  }
}

# -----------------------------------------------------------------------------
# Aliyun DNS — domain & A record
# -----------------------------------------------------------------------------
data "alicloud_dns_domains" "default" {
  domain_name = var.domain
}

resource "alicloud_dns_record" "apex" {
  count       = length(data.alicloud_dns_domains.default.domains) > 0 ? 1 : 0
  name        = var.domain
  host_record = "@"
  type        = "A"
  value       = alicloud_eip.app.ip_address
  ttl         = 600
}

resource "alicloud_dns_record" "www" {
  count       = length(data.alicloud_dns_domains.default.domains) > 0 ? 1 : 0
  name        = var.domain
  host_record = "www"
  type        = "A"
  value       = alicloud_eip.app.ip_address
  ttl         = 600
}
