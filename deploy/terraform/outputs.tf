# =============================================================================
# LingBo — Terraform outputs
# =============================================================================

output "ecs_public_ip" {
  description = "Public IP of the app ECS"
  value       = alicloud_eip.app.ip_address
}

output "ecs_id" {
  description = "ECS instance id"
  value       = alicloud_instance.app.id
}

output "rds_endpoint" {
  description = "RDS PostgreSQL connection endpoint (private)"
  value       = alicloud_db_instance.postgres.connection_string
}

output "redis_endpoint" {
  description = "Redis connection endpoint (private)"
  value       = alicloud_kvstore_instance.redis.connection_domain
}

output "oss_bucket" {
  description = "OSS bucket for media"
  value       = alicloud_oss_bucket.media.bucket
}

output "oss_bucket_domain" {
  description = "OSS bucket endpoint"
  value       = alicloud_oss_bucket.media.extranet_endpoint
}

output "slb_dns" {
  description = "Public SLB DNS name"
  value       = alicloud_slb.main.address
}

# -----------------------------------------------------------------------------
# Cost estimate (rough, ¥ / month)
# -----------------------------------------------------------------------------
output "estimated_monthly_cost_cny" {
  description = "Rough monthly cost estimate in CNY for the MVP footprint"
  value = {
    ecs        = "~ ¥150"   # 2C4G burstable + 5Mbps EIP
    rds        = "~ ¥500"   # 1C1G PG, 20GB
    redis      = "~ ¥200"   # 1GB community
    oss        = "~ ¥50"    # storage + requests (scales with media)
    slb        = "~ ¥50"    # 5Mbps pay-by-traffic
    acr        = "~ ¥20"    # container registry
    ssl        = "¥0"       # free DV cert
    monitoring = "~ ¥100"   # Prometheus + Grafana host overhead
    total      = "~ ¥1,070" # headroom under ¥3,000 budget
  }
}
