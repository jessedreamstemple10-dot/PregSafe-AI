# PregSafe AI on Huawei Cloud — Terraform skeleton (ECS + RDS + DCS + OBS).
#
# STATUS: ready-to-apply skeleton for the competition resource-distribution
# window (Jan-Mar 2027). Nothing here has been applied — there is no Huawei
# account/voucher in this environment yet. Fill the variables (copy from the
# Huawei console: AZ, flavors, image ID), then:
#   terraform init && terraform plan && terraform apply
# Credentials: configure via environment (HW_ACCESS_KEY / HW_SECRET_KEY) or a
# provider block in a local-only file — NEVER commit keys. Add *.tfvars with
# secrets to .gitignore if you create one.
terraform {
  required_providers {
    huaweicloud = {
      source  = "huaweicloud/huaweicloud"
      version = "~> 1.50"
    }
  }
}

variable "region" {
  description = "Huawei Cloud region, e.g. af-south-1 (Johannesburg) — verify in console."
  type        = string
  default     = "af-south-1"
}
variable "az" {
  description = "Availability zone name from the console, must exist in the region."
  type        = string
}
variable "ecs_flavor" {
  description = "ECS flavor ID, e.g. s6.small.2 (2 vCPU) — verify in console."
  type        = string
}
variable "image_id" {
  description = "ECS system image ID (Ubuntu 22.04/24.04) from the console."
  type        = string
}
variable "rds_flavor" {
  description = "RDS flavor ID, e.g. rds.pg.s1.medium.2 — verify in console."
  type        = string
}
variable "db_admin_password" {
  description = "RDS admin password — supply via TF_VAR_db_admin_password, never commit."
  type        = string
  sensitive   = true
}

provider "huaweicloud" {
  region = var.region
}

resource "huaweicloud_vpc" "main" {
  name = "pregsafe-vpc"
  cidr = "10.0.0.0/16"
}

resource "huaweicloud_vpc_subnet" "backend" {
  name       = "pregsafe-subnet"
  cidr       = "10.0.1.0/24"
  gateway_ip = "10.0.1.1"
  vpc_id     = huaweicloud_vpc.main.id
}

resource "huaweicloud_networking_secgroup" "backend" {
  name = "pregsafe-sg"
}

resource "huaweicloud_networking_secgroup_rule" "backend_ssh" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 22
  port_range_max    = 22
  security_group_id = huaweicloud_networking_secgroup.backend.id
  remote_ip_prefix  = "0.0.0.0/0" # TODO: restrict to your IP before production.
}

resource "huaweicloud_networking_secgroup_rule" "backend_http" {
  direction         = "ingress"
  ethertype         = "IPv4"
  protocol          = "tcp"
  port_range_min    = 80
  port_range_max    = 80
  security_group_id = huaweicloud_networking_secgroup.backend.id
  remote_ip_prefix  = "0.0.0.0/0"
}

# ECS host for the FastAPI backend container (or use this node for CCE later).
resource "huaweicloud_compute_instance" "backend" {
  name               = "pregsafe-backend-ecs"
  availability_zone  = var.az
  flavor_id          = var.ecs_flavor
  image_id           = var.image_id
  security_group_ids = [huaweicloud_networking_secgroup.backend.id]

  network {
    uuid = huaweicloud_vpc_subnet.backend.id
  }

  # Debian/Ubuntu cloud images commonly use /dev/vda; check your image first.
  disk {
    size        = "40"
    type        = "SAS"
    boot_index  = 0
    auto_delete = "true"
  }
}

# RDS for PostgreSQL — production store for users/reminders/conversations
# (migration path from D1/in-memory/SQLite; see README.md in this folder).
resource "huaweicloud_rds_instance" "main" {
  name                = "pregsafe-rds"
  availability_zone   = [var.az]
  flavor              = var.rds_flavor
  vpc_id              = huaweicloud_vpc.main.id
  subnet_id           = huaweicloud_vpc_subnet.backend.id
  security_group_id   = huaweicloud_networking_secgroup.backend.id
  db {
    type    = "PostgreSQL"
    version = "14"
    port    = "5432"
  }
  volume {
    type = "ULTRAHIGH"
    size = 20
  }
  backup_strategy {
    start_time = "02:00+01:00"
    keep_days  = 7
  }
  db_admin_password = var.db_admin_password
}

# DCS Redis — sessions, rate limiting and response caching.
resource "huaweicloud_dcs_instance" "cache" {
  name              = "pregsafe-dcs"
  engine            = "Redis"
  engine_version    = "6.0"
  availability_zone = var.az
  flavor            = "redis.ha.atomic.2" # TODO: verify flavor exists in your region.
  vpc_id            = huaweicloud_vpc.main.id
  network_id        = huaweicloud_vpc_subnet.backend.id
  security_group_id = huaweicloud_networking_secgroup.backend.id
  capacity          = 1
  capacity_unit     = "GB"
}

# OBS bucket for label photos / exports (static mirror optional).
resource "huaweicloud_obs_bucket" "assets" {
  bucket        = "pregsafe-assets-${var.region}"
  acl           = "private"
  storage_class = "STANDARD"
}

output "ecs_id" {
  value = huaweicloud_compute_instance.backend.id
}
output "rds_connection" {
  value = huaweicloud_rds_instance.main.connections[0].private_ip
}
output "obs_bucket" {
  value = huaweicloud_obs_bucket.assets.bucket
}
