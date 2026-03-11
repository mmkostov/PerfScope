output "id" {
  description = "Server ID"
  value       = hcloud_server.this.id
}

output "ipv4_address" {
  description = "Public IPv4"
  value       = hcloud_server.this.ipv4_address
}

output "name" {
  description = "Server name"
  value       = hcloud_server.this.name
}
