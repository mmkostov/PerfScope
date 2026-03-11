variable "hcloud_token" {
  description = "Hetzner Cloud API token"
  type        = string
  sensitive   = true
}

variable "ssh_keys" {
  description = "Hetzner SSH key names"
  type        = list(string)
}

variable "location" {
  description = "Hetzner location"
  type        = string
  default     = "fsn1"
}

variable "server_image" {
  description = "Server image"
  type        = string
  default     = "ubuntu-24.04"
}

variable "app_server_type" {
  description = "Server type for app node"
  type        = string
  default     = "cx22"
}

variable "data_server_type" {
  description = "Server type for data node"
  type        = string
  default     = "cx22"
}

variable "monitoring_server_type" {
  description = "Server type for monitoring node"
  type        = string
  default     = "cx22"
}

variable "monitoring_access_cidrs" {
  description = "CIDRs allowed to access monitoring endpoints"
  type        = list(string)
  default     = ["0.0.0.0/0", "::/0"]
}
