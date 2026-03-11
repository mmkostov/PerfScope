terraform {
  required_version = ">= 1.7.0"

  required_providers {
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "~> 1.52"
    }
  }
}

provider "hcloud" {
  token = var.hcloud_token
}

locals {
  common_labels = {
    project = "perfscope"
    env     = "prod"
  }
}

module "app_vps" {
  source      = "../../modules/vps"
  name        = "perfscope-app"
  server_type = var.app_server_type
  image       = var.server_image
  location    = var.location
  ssh_keys    = var.ssh_keys
  labels      = merge(local.common_labels, { role = "app" })
}

module "data_vps" {
  source      = "../../modules/vps"
  name        = "perfscope-data"
  server_type = var.data_server_type
  image       = var.server_image
  location    = var.location
  ssh_keys    = var.ssh_keys
  labels      = merge(local.common_labels, { role = "data" })
}

module "monitoring_vps" {
  source      = "../../modules/vps"
  name        = "perfscope-monitoring"
  server_type = var.monitoring_server_type
  image       = var.server_image
  location    = var.location
  ssh_keys    = var.ssh_keys
  labels      = merge(local.common_labels, { role = "monitoring" })
}

resource "hcloud_firewall" "perfscope" {
  name = "perfscope-firewall"

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "22"
    source_ips = ["0.0.0.0/0", "::/0"]
  }

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "80"
    source_ips = ["0.0.0.0/0", "::/0"]
  }

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "443"
    source_ips = ["0.0.0.0/0", "::/0"]
  }

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "3001"
    source_ips = var.monitoring_access_cidrs
  }

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "9090"
    source_ips = var.monitoring_access_cidrs
  }

  rule {
    direction  = "in"
    protocol   = "tcp"
    port       = "9093"
    source_ips = var.monitoring_access_cidrs
  }

  apply_to {
    server = module.app_vps.id
  }

  apply_to {
    server = module.data_vps.id
  }

  apply_to {
    server = module.monitoring_vps.id
  }
}
