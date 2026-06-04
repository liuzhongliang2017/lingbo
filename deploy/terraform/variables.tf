# =============================================================================
# LingBo — Terraform variables
# =============================================================================

variable "region" {
  description = "Aliyun region"
  type        = string
  default     = "cn-hangzhou"
}

variable "domain" {
  description = "Primary domain (e.g. lingbo.example.com)"
  type        = string
  default     = "lingbo.example.com"
}

variable "admin_cidr" {
  description = "CIDR allowed to SSH to ECS (e.g. office IP / VPN range)"
  type        = string
  default     = "1.2.3.4/32"
}

# ---- ECS --------------------------------------------------------------------
variable "ecs_instance_type" {
  description = "ECS instance type for the app node (MVP: 2C4G)"
  type        = string
  default     = "ecs.t6-c1m2.large" # 2 vCPU, 4 GB — burstable
}

variable "ecs_password" {
  description = "Root password for the ECS (rotate after provisioning)"
  type        = string
  sensitive   = true
}

# ---- RDS --------------------------------------------------------------------
variable "rds_instance_type" {
  description = "RDS PostgreSQL instance class (MVP: 1C1G)"
  type        = string
  default     = "pg.n2.small.1"
}

variable "db_user" {
  type    = string
  default = "lingbo"
}

variable "db_name" {
  type    = string
  default = "lingbo"
}

variable "db_password" {
  type      = string
  sensitive = true
}

# ---- Redis ------------------------------------------------------------------
variable "redis_instance_class" {
  type    = string
  default = "redis.master.small.default"
}

variable "redis_password" {
  type      = string
  sensitive = true
}

# ---- OSS --------------------------------------------------------------------
variable "oss_bucket_name" {
  description = "Globally unique OSS bucket name"
  type        = string
  default     = "lingbo-mvp-media"
}

# ---- TLS --------------------------------------------------------------------
variable "enable_https" {
  type    = bool
  default = true
}

variable "ssl_cert_pem" {
  type      = string
  default   = ""
  sensitive = true
}

variable "ssl_key_pem" {
  type      = string
  default   = ""
  sensitive = true
}
